import datetime
import decimal
import json
import re
import uuid

import psycopg2
from psycopg2 import sql

from odoo import _, api, models, sql_db
from odoo.exceptions import AccessError, UserError, ValidationError


MAX_QUERY_LENGTH = 20_000
MAX_RESULT_ROWS = 1_000
STATEMENT_TIMEOUT_MS = 5_000
DEFAULT_DATABASE_ROLE = "odoo_spreadsheet_report"


class SpreadsheetQueryRunner(models.AbstractModel):
    _name = "spreadsheet.query.runner"
    _description = "Read-only Spreadsheet SQL Query Runner"

    @api.model
    def execute_query(self, query, include_headers=False):
        """Execute a SQL query with a restricted PostgreSQL role.

        The query is wrapped in a subquery to enforce a server-side row limit.
        The separate connection is always opened in read-only mode. PostgreSQL
        permissions on the configured role are the primary data-access boundary.
        """
        self._check_query_access()
        query = self._validate_query(query)
        database_role = self._get_database_role()

        connection = sql_db.db_connect(self.env.cr.dbname, readonly=True)
        try:
            with connection.cursor() as cr:
                self._prepare_cursor(cr, database_role)
                self._execute_limited_query(cr, query)
                column_names = [column.name for column in cr.description]
                rows = cr.fetchmany(MAX_RESULT_ROWS + 1)
        except psycopg2.Error as error:
            message = getattr(error.diag, "message_primary", None) or str(error)
            raise UserError(_("The SQL query could not be executed: %s", message)) from error

        if len(rows) > MAX_RESULT_ROWS:
            raise ValidationError(
                _("The query returned more than %s rows.", MAX_RESULT_ROWS)
            )

        return self._to_spreadsheet_matrix(column_names, rows, bool(include_headers))

    def _check_query_access(self):
        if not self.env.user.has_group("spreadsheet_query.group_spreadsheet_query"):
            raise AccessError(_("You are not allowed to execute spreadsheet SQL queries."))

    @api.model
    def _validate_query(self, query):
        if not isinstance(query, str):
            raise ValidationError(_("The SQL query must be text."))
        query = query.strip()
        if not query:
            raise ValidationError(_("The SQL query cannot be empty."))
        if len(query) > MAX_QUERY_LENGTH:
            raise ValidationError(
                _("The SQL query cannot exceed %s characters.", MAX_QUERY_LENGTH)
            )
        if "\x00" in query:
            raise ValidationError(_("The SQL query contains an invalid null byte."))
        if ";" in query:
            raise ValidationError(
                _("Semicolons are not allowed in spreadsheet SQL queries.")
            )
        if not re.match(r"^(SELECT|WITH)\b", query, flags=re.IGNORECASE):
            raise ValidationError(_("Only SELECT queries are allowed."))
        return query

    @api.model
    def _get_database_role(self):
        role = (
            self.env["ir.config_parameter"]
            .sudo()
            .get_param("spreadsheet_query.database_role", DEFAULT_DATABASE_ROLE)
            .strip()
        )
        if not role:
            raise ValidationError(_("No database role is configured for spreadsheet queries."))
        return role

    @api.model
    def _prepare_cursor(self, cr, database_role):
        if not cr.readonly:
            raise UserError(_("A read-only database cursor could not be acquired."))
        cr.execute(
            sql.SQL("SET LOCAL ROLE {}").format(sql.Identifier(database_role))
        )
        cr.execute("SET LOCAL search_path = reporting, pg_catalog")
        cr.execute("SET LOCAL row_security = on")
        cr.execute("SET LOCAL statement_timeout = %s", [STATEMENT_TIMEOUT_MS])
        cr.execute("SET LOCAL lock_timeout = %s", [STATEMENT_TIMEOUT_MS])
        cr.execute("SET LOCAL idle_in_transaction_session_timeout = %s", [STATEMENT_TIMEOUT_MS])

    @api.model
    def _execute_limited_query(self, cr, query):
        # Embedding the query inside a subquery enforces the result limit. The
        # read-only transaction and restricted role remain mandatory because a
        # WITH clause may contain modifying commands.
        limited_query = sql.SQL(
            "SELECT * FROM ({query}) AS spreadsheet_query_result LIMIT {limit}"
        ).format(
            query=sql.SQL(query),
            limit=sql.Literal(MAX_RESULT_ROWS + 1),
        )
        cr.execute(limited_query)
        if cr.description is None:
            raise ValidationError(_("The SQL statement did not return a result set."))

    @api.model
    def _to_spreadsheet_matrix(self, column_names, rows, include_headers):
        # o-spreadsheet matrices are column-major: matrix[column][row].
        matrix = []
        for column_index, column_name in enumerate(column_names):
            column = []
            if include_headers:
                column.append({"value": column_name})
            column.extend(
                {"value": self._normalize_value(row[column_index])} for row in rows
            )
            if not column:
                column.append({"value": ""})
            matrix.append(column)

        # A spreadsheet function must return a non-empty matrix.
        return matrix or [[{"value": ""}]]

    @api.model
    def _normalize_value(self, value):
        if value is None:
            return ""
        if isinstance(value, (str, bool, int, float)):
            return value
        if isinstance(value, decimal.Decimal):
            return float(value)
        if isinstance(value, datetime.datetime):
            return value.isoformat(sep=" ")
        if isinstance(value, (datetime.date, datetime.time)):
            return value.isoformat()
        if isinstance(value, datetime.timedelta):
            return value.total_seconds() / 86_400
        if isinstance(value, uuid.UUID):
            return str(value)
        if isinstance(value, (dict, list, tuple)):
            return json.dumps(value, ensure_ascii=False, default=str)
        if isinstance(value, memoryview):
            value = value.tobytes()
        if isinstance(value, bytes):
            try:
                return value.decode()
            except UnicodeDecodeError:
                raise ValidationError(
                    _("Binary query results must contain UTF-8 text.")
                ) from None
        return str(value)
