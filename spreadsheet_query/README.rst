Spreadsheet SQL Query
=====================

Adds the spilling spreadsheet function ``ODOO.QUERY``::

    =ODOO.QUERY("SELECT id, name FROM res_partner", TRUE)

The optional second argument includes column headers.

Security
--------

Queries run on a separate PostgreSQL connection created with ``readonly=True``.
Odoo configures that database session as read-only before the query is executed,
so PostgreSQL rejects writes, including writes attempted by a data-modifying CTE
or database function.

No PostgreSQL role or server administration is required, making the module
compatible with managed environments such as Odoo.sh.

Users must belong to the ``Execute SQL queries in spreadsheets`` group. Because
the normal Odoo database user can read Odoo tables, only trusted users should be
assigned to this group. SQL queries bypass Odoo record rules and field access
rights.

Additional protections are:

* PostgreSQL read-only session, verified before execution
* five-second statement, lock, and idle transaction timeouts
* maximum 1,000 returned rows
* maximum 20,000 query characters
* only queries beginning with ``SELECT`` or ``WITH``
* semicolons are rejected
* explicit Odoo permission group for function execution

Usage
-----

Data without headers::

    =ODOO.QUERY("SELECT id, name FROM res_partner ORDER BY id LIMIT 10")

Data with headers::

    =ODOO.QUERY("SELECT id, name FROM res_partner ORDER BY id LIMIT 10", TRUE)

KPI returning two horizontally spilled cells::

    =ODOO.QUERY("SELECT value, last_value FROM monthly_sales_kpi")

Results refresh when opening the spreadsheet and with
``Data > Refresh all data``. Public dashboard shares use frozen values and do
not execute SQL.
