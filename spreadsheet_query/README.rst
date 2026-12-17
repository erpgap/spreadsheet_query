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

All internal Odoo users can execute queries so that shared internal dashboards
refresh for their viewers. Portal and public users are rejected. Queries use the
normal Odoo database user and therefore bypass Odoo record rules and field
access rights; any internal user can submit an arbitrary read-only query.

Additional protections are:

* PostgreSQL read-only session, verified before execution
* five-second statement, lock, and idle transaction timeouts
* maximum 1,000 returned rows
* maximum 20,000 query characters
* only queries beginning with ``SELECT`` or ``WITH``
* semicolons are rejected
* execution restricted to authenticated internal Odoo users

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
