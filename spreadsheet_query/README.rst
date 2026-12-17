Spreadsheet SQL Query
=====================

Adds the spilling spreadsheet function ``ODOO.QUERY``::

    =ODOO.QUERY("SELECT id, name FROM reporting.customers", TRUE)

The optional second argument includes column headers.

Security
--------

Queries run on a separate PostgreSQL read-only connection and switch to the
restricted role configured by the ``spreadsheet_query.database_role`` system
parameter. The default role is ``odoo_spreadsheet_report``.

The module deliberately does not run queries as the Odoo database owner. Before
using the function, create a reporting schema and restricted role. Replace
``odoo`` with the PostgreSQL login used by the Odoo service::

    CREATE SCHEMA IF NOT EXISTS reporting;
    CREATE ROLE odoo_spreadsheet_report NOLOGIN;
    GRANT USAGE ON SCHEMA reporting TO odoo_spreadsheet_report;
    GRANT SELECT ON ALL TABLES IN SCHEMA reporting TO odoo_spreadsheet_report;
    ALTER DEFAULT PRIVILEGES IN SCHEMA reporting
        GRANT SELECT ON TABLES TO odoo_spreadsheet_report;
    GRANT odoo_spreadsheet_report TO odoo;

Grant access only to reviewed reporting views or tables. Do not grant the role
membership in the Odoo database-owner role.

Additional protections are:

* PostgreSQL read-only session
* ``SET LOCAL ROLE`` to the restricted reporting role
* five-second statement and lock timeouts
* maximum 1,000 returned rows
* maximum 20,000 query characters
* only queries beginning with ``SELECT`` or ``WITH``
* semicolons are rejected
* explicit Odoo permission group for function execution

Usage
-----

Data without headers::

    =ODOO.QUERY("SELECT id, name FROM reporting.customers")

Data with headers::

    =ODOO.QUERY("SELECT id, name FROM reporting.customers", TRUE)

KPI returning two horizontally spilled cells::

    =ODOO.QUERY("SELECT value, last_value FROM reporting.monthly_sales_kpi")

Results refresh when opening the spreadsheet and with
``Data > Refresh all data``. Public dashboard shares use frozen values and do
not execute SQL.
