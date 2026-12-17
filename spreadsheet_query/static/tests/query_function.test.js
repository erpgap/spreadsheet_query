import { expect, test } from "@odoo/hoot";
import { animationFrame } from "@odoo/hoot-mock";
import { setCellContent } from "@spreadsheet/../tests/helpers/commands";
import { getCellValue } from "@spreadsheet/../tests/helpers/getters";
import { createModelWithDataSource } from "@spreadsheet/../tests/helpers/model";

test("ODOO.QUERY spills query results and refreshes", async () => {
    let callCount = 0;
    const { model } = await createModelWithDataSource({
        mockRPC: async (_route, args) => {
            if (
                args.model === "spreadsheet.query.runner" &&
                args.method === "execute_query"
            ) {
                callCount++;
                return [
                    [{ value: "id" }, { value: callCount }],
                    [{ value: "name" }, { value: `Result ${callCount}` }],
                ];
            }
        },
    });

    setCellContent(model, "A1", '=ODOO.QUERY("SELECT id, name FROM reporting.example", TRUE)');
    await animationFrame();

    expect(getCellValue(model, "A1")).toBe("id");
    expect(getCellValue(model, "A2")).toBe(1);
    expect(getCellValue(model, "B1")).toBe("name");
    expect(getCellValue(model, "B2")).toBe("Result 1");

    model.dispatch("REFRESH_ALL_DATA_SOURCES");
    await animationFrame();

    expect(getCellValue(model, "A2")).toBe(2);
    expect(getCellValue(model, "B2")).toBe("Result 2");
});
