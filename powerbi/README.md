# Olist Delivery Reliability | Power BI Project

**Built against Microsoft's official Power BI Project, PBIR and TMDL schemas. It has not been opened in Power BI Desktop and needs testing on Windows.** This is a native `.pbip` source project, not a `.pbix` report or an exported `.pbit` template.

## Open on Windows

1. Download [Olist_Delivery_Reliability_PBIP.zip](Olist_Delivery_Reliability_PBIP.zip). In Windows Explorer, select **Extract All** to a short local path, for example `C:\OlistPBIP`. Keep the `.Report` and `.SemanticModel` folders beside the `.pbip` file and keep their names intact. Do not download the `.pbip` file by itself.
2. Open `Olist_Delivery_Reliability.pbip` in a current [Power BI Desktop for Windows](https://learn.microsoft.com/en-us/power-bi/fundamentals/desktop-get-the-desktop), not the Report Server edition. If an older installation rejects a schema or feature, update Desktop and check the Power BI Project/PBIR options available in your build.
3. Select **Home → Refresh** on first open. No imported data cache is included. The five M partitions contain the public aggregate snapshot, so a website login, CSV path, service workspace or other credentials should not be required. If Power BI prompts unexpectedly, inspect the partition in **Transform data** before providing any credentials.
4. Check the default cards: **96,203 delivered**, **6,531 late**, **6.8% late**. With seller **SP**, customer **RJ** and all months: **8,111**, **1,152**, **14.2%**. The review panel stays fixed at about **22.9 vs 2.8 percentage points** because its model table is disconnected.
5. After checking the visuals, save a copy as `.pbix` in Desktop if you need a single Power BI report file. For a genuine `.pbit`, open and refresh this project in Desktop, then select [File → Export → Power BI template](https://learn.microsoft.com/en-us/power-bi/create-reports/desktop-templates). No `.pbit` is supplied here because no verified offline conversion from the enhanced PBIR project to a native template was available.

## Files and checks

- `Olist_Delivery_Reliability.pbip` points to the enhanced-format `.Report` folder; `definition.pbir` uses a relative path to its sibling `.SemanticModel`.
- The report has one page and nine visuals: a heading, three slicers, KPI cards, a monthly late-rate line, an assigned-route table, a fixed review-gap bar chart and an explanatory note.
- The model has five import tables, three active one-to-many relationships and twelve measures. It uses the same [dashboard aggregate fixture](../docs/data.json), with no raw order rows, review text or personal data.
- The report project passed Microsoft's Power BI report-authoring CLI validation with no errors or warnings. Microsoft Analysis Services TOM serialized and reloaded the TMDL. Microsoft's Power Query parser checked the five M partitions, and the compressed payloads were independently matched to the dashboard fixture. These are file-level checks: DAX execution, import refresh and report rendering remain unverified in Windows Desktop.
- Desktop may auto-upgrade the report schema or theme on save. Depending on the installed version, text sizing, card layout, visual roles or report filters could require a small adjustment. If an import error appears, use [the manual build guide](../POWERBI_GUIDE.md) to import the flat aggregate CSV and recreate the same measures.

References: [Power BI Projects](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-overview) · [Report/semantic model binding and enhanced PBIR](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-report) · [Semantic model project format](https://learn.microsoft.com/en-us/power-bi/developer/projects/projects-dataset) · [TMDL](https://learn.microsoft.com/en-us/analysis-services/tmdl/tmdl-overview).

Data: [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), CC BY-NC-SA 4.0. See [attribution and license](../LICENSE.md). Independent, historical portfolio analysis.
