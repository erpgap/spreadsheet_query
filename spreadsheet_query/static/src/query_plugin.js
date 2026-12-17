/** @odoo-module **/

import { EvaluationError, helpers, registries } from "@odoo/o-spreadsheet";
import { OdooUIPlugin } from "@spreadsheet/plugins";
import { _t } from "@web/core/l10n/translation";

const { arg, toBoolean, toString } = helpers;
const { featurePluginRegistry, functionRegistry } = registries;

const RUNNER_MODEL = "spreadsheet.query.runner";
const RUNNER_METHOD = "execute_query";
const CACHE_KEY_PREFIX = `${RUNNER_MODEL}/${RUNNER_METHOD}(`;

export class SpreadsheetQueryPlugin extends OdooUIPlugin {
    static getters = /** @type {const} */ (["getSpreadsheetQueryResult"]);

    constructor(config) {
        super(config);
        this.serverData = config.custom.odooDataProvider?.serverData;
    }

    getSpreadsheetQueryResult(query, includeHeaders) {
        if (!this.serverData) {
            throw new EvaluationError(_t("The Odoo data provider is not available."));
        }
        return this.serverData.get(RUNNER_MODEL, RUNNER_METHOD, [query, includeHeaders]);
    }

    handle(command) {
        if (command.type !== "REFRESH_ALL_DATA_SOURCES" || !this.serverData) {
            return;
        }
        for (const key of Object.keys(this.serverData.cache)) {
            if (key.startsWith(CACHE_KEY_PREFIX)) {
                delete this.serverData.cache[key];
            }
        }
        this.dispatch("EVALUATE_CELLS");
    }
}

featurePluginRegistry.add("SpreadsheetQueryPlugin", SpreadsheetQueryPlugin);

functionRegistry.add("ODOO.QUERY", {
    description: _t("Execute an approved read-only SQL query and spill its result."),
    args: [
        arg("query (string)", _t("The SQL SELECT query to execute.")),
        arg(
            "include_headers (boolean, default=FALSE)",
            _t("Whether the first spilled row should contain column names.")
        ),
    ],
    category: "Odoo",
    compute: function (query, includeHeaders) {
        const sqlQuery = toString(query, this.locale);
        const withHeaders = includeHeaders === undefined ? false : toBoolean(includeHeaders);
        return this.getters.getSpreadsheetQueryResult(sqlQuery, withHeaders);
    },
});
