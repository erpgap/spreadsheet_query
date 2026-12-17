{
    "name": "Spreadsheet SQL Query",
    "version": "19.0.1.1.0",
    "category": "Productivity/Spreadsheet",
    "summary": "Read-only SQL query function for Odoo spreadsheets",
    "author": "Xplore",
    "license": "AGPL-3",
    "depends": ["spreadsheet"],
    "data": [
        "security/spreadsheet_query_security.xml",
    ],
    "assets": {
        "spreadsheet.o_spreadsheet": [
            "spreadsheet_query/static/src/**/*.js",
        ],
        "web.assets_unit_tests": [
            "spreadsheet_query/static/tests/**/*.js",
        ],
    },
    "installable": True,
    "application": False,
}
