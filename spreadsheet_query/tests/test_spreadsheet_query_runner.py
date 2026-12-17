import datetime
import decimal
from unittest.mock import patch

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import TransactionCase, tagged

from odoo.addons.spreadsheet_query.models import spreadsheet_query_runner


class _Column:
    def __init__(self, name):
        self.name = name


class _FakeCursor:
    readonly = True

    def __init__(self, rows):
        self.description = [_Column("id"), _Column("name")]
        self.rows = rows
        self.executed = []

    def __enter__(self):
        return self

    def __exit__(self, exception_type, exception, traceback):
        return False

    def execute(self, query, params=None):
        self.executed.append((query, params))

    def fetchmany(self, size):
        return self.rows[:size]


class _FakeConnection:
    def __init__(self, cursor):
        self._cursor = cursor

    def cursor(self):
        return self._cursor


@tagged("post_install", "-at_install")
class TestSpreadsheetQueryRunner(TransactionCase):
    def test_query_returns_column_major_matrix(self):
        cursor = _FakeCursor([(1, "One"), (2, "Two")])
        connection = _FakeConnection(cursor)

        with patch.object(
            spreadsheet_query_runner.sql_db,
            "db_connect",
            return_value=connection,
        ):
            result = self.env["spreadsheet.query.runner"].execute_query(
                "SELECT id, name FROM res_partner",
                True,
            )

        self.assertEqual(
            result,
            [
                [{"value": "id"}, {"value": 1}, {"value": 2}],
                [{"value": "name"}, {"value": "One"}, {"value": "Two"}],
            ],
        )

    def test_query_validation(self):
        runner = self.env["spreadsheet.query.runner"]
        for query in ("", "DELETE FROM x", "SELECT 1; SELECT 2"):
            with self.assertRaises(ValidationError):
                runner._validate_query(query)

    def test_result_value_normalization(self):
        runner = self.env["spreadsheet.query.runner"]
        self.assertEqual(runner._normalize_value(decimal.Decimal("1.25")), 1.25)
        self.assertEqual(
            runner._normalize_value(datetime.date(2026, 1, 2)),
            "2026-01-02",
        )
        self.assertEqual(runner._normalize_value(None), "")

    def test_internal_user_is_allowed(self):
        user = self.env["res.users"].create(
            {
                "name": "Spreadsheet query internal user",
                "login": "spreadsheet-query-internal-user",
                "group_ids": [(6, 0, [self.env.ref("base.group_user").id])],
            }
        )
        self.env["spreadsheet.query.runner"].with_user(user)._check_query_access()

    def test_portal_user_is_rejected(self):
        user = self.env["res.users"].create(
            {
                "name": "Spreadsheet query portal user",
                "login": "spreadsheet-query-portal-user",
                "group_ids": [(6, 0, [self.env.ref("base.group_portal").id])],
            }
        )
        with self.assertRaises(AccessError):
            self.env["spreadsheet.query.runner"].with_user(user)._check_query_access()
