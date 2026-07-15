# PyUber Automated Data Analysis & Wafer Map Reporting Pipeline

> IMPORTANT: You must follow the Step 2 CATTS report download BKM exactly, otherwise the CATTS raw report may miss critical WLA lot/wafer/die fields required for SDHMT data pull in Step 3 and Step 4.

This application automates the process of querying Intel manufacturing data using `PyUber`, aggregating results from multiple data sources, computing Lot and Wafer level dimensional rollups, generating dynamic Wafer Heatmaps, and producing automated comprehensive PowerPoint reporting deliverables.

## Features

-   **Interactive GUI**: A user-friendly Tkinter pop-up window to input:
    -   **Lot IDs**: Supports single or multiple IDs (comma or newline separated).
    -   **Products**: Filter by one or multiple product strings (e.g., `%8FST%`).
    -   **Time Window**: Select a lookback period in days or a specific date range.
-   **Dynamic SQL Generation**: Constructs complex database queries parsing `query.sql` using `OR` conditions for multi-lot tracking. Automatically extracts the top-level 4-character BOM `DEVREVSTEP` (e.g. `8PXJ`) identifiers for mapping metadata downstream.
-   **Automated Data Dimensional Modeling**:
    -   Computes deep pivots and lot groupings on Interface Bin (IB) and Functional Bin (FB) pass/fail datasets.
    -   Produces `SDHMT die level data.csv`, `wafer level rollup.xlsx`, and `lot level rollup.xlsx` populated deeply with explicit `WAFER_SCRIBE` and dynamic `DEVREVSTEP` tracking identifiers.
    -   Dynamically collapses sparse groupings and trims flat 0-count columns.
-   **Intelligent PowerPoint Report Generation**:
    -   Generates `SDHMT_Report.pptx` via `python-pptx` wrapped in a native 16:9 Widescreen context. Stamped natively with current generation date strings and active run filters.
    -   Outputs high-visibility pastel colorcoded IB & FB wafer heatmaps per lot and per wafer dynamically mapped against standard dictionaries (`all_product_maps.json`) driven seamlessly by the row's extracted `DEVREVSTEP` BOM identity. Features precisely controlled `MultipleLocator(1)` scaled axis tick marks logic. 
    -   Applies complex Table level validations: Auto-colored Red text counts for true fails. Safe test indicators (`IB1`, `FB9301`, `IB93`, etc.) are safely anchored in standard black. `IB6` & `FB6` (Skipped Test) geometries display in unique Tint Yellow cells and enforce black text constraints.
    -   Includes built-in interactive slide-to-slide OpenXML Hyperlinking from summary tables down to dimensional detail slides for simple drill-down navigation.
-   **Drill-down Failure Summary Maps**:
    -   Produces `SDHMT reject bin summary.pptx` (Fail Bin Summary PPT) mapping specific wafers returning critical Interface Bin failures natively in 16:9 widescreen format. Excludes healthy markers and non-true fails (purges all `IB6` items).
    -   Constrains explicit red alert boundary coloring to accurately overlay precisely upon exact failure matrix targets (`s=40`).
    -   Generates explicitly printed cartesian failure coordinate pairs (X, Y) logically laid out beneath map heatmaps.
- **Automated Missing Map Detection & Ingestion**:
    - Includes a built in node `WaferMapCheckNode` executed directly after database querying. It intersects the extracted `DEVREVSTEP` BOM 4-character codes (e.g., `8PA9`) from the dataset and scans `all_product_maps.json`.
    - If a wafer background geometry map is missing for that specific BOM code, the execution intercepts and pops up a Tkinter instruction menu, prompting the user with exact steps to query CATTS and download an example product map `.xlsx` payload.
    - Generates a UI File picker window so the user can directly upload this missing map payload.
    - Intelligently assembles and constructs an overlapping union map of X, Y coordinates simultaneously parsed across all internal wafers in the `.xlsx` document; resolving empty dies omitted due to earlier uncaptured operations.
    - Stores the newly aggregated base layout footprint permanently under the missing BOM code directly to `all_product_maps.json`. Processing logically resumes seamlessly.

## Installation

1.  **Clone the repository**:
    ```bash
    git clone https://github.com/intel-sandbox/pocketflow-SQH-SDHMT-wafermap-generator-share.git
    cd pocketflow-SQH-SDHMT-wafermap-generator-share
    ```

2.  **Request `all_product_maps.json`**:
    *   **CRITICAL**: The required `all_product_maps.json` file containing wafer geometries is proprietary and **not included** in this repository.
    *   After cloning, you must explicitly ask the author (**Yang1.Xiang**) for the `all_product_maps.json` file.
    *   Place the file exactly at this path: `domain-knowledge/wafer-map/all_product_maps.json` before proceeding.

3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

## Usage Instructions

### Required Run Order

The workflow now enforces strict gating between steps to avoid crash cascades when AQUA is unstable.

Required sequence:
1. Run Step 1-4 first:
```bash
python main.py --stop-after-step 4
```
2. Step 5 runs automatically after Step 1-4 passes.
3. Step 6 runs automatically only when Step 5 passes.
4. If Step 5 fails, the workflow stops at Step 5 and shows the failure reason.

Optional stop controls:
```bash
python main.py --stop-after-step 4
python main.py --stop-after-step 5
python main.py --stop-after-step 6
```

Important behavior:
- `main.py` default is `--stop-after-step 6` (full run).
- After Step 1-4, a popup shows pass/fail and row-level details.
- After Step 5, a popup shows pass/fail with fetched VID/row counts or failure reason.
- Step 6 validates that `CATTS-cleaned` contains populated `Class IB`/`Class FB` before report generation.

### 1. Run the Application
Execute the main script from your terminal:
```bash
python main.py
```

### Step 1 Input Rules For IOE Workflow

The Step 1 popup now supports both single-wafer and multi-wafer input.

Accepted input methods:
- Single `Lot7_WID3`, for example `C442Y19_017`
- Single `Lot8_WID3`, for example `C525Y9K0_102`
- Multi-wafer paste from an Excel column, one wafer per line
- Multi-wafer paste separated by tab, space, comma, or semicolon

Normalization behavior:
- `Lot7_WID3` is used directly after 3-digit WID normalization.
- `Lot8_WID3` is automatically converted to `Lot7_WID3` by trimming the lot token to 7 characters.
    - Example: `C525Y9K0_102` becomes `C525Y9K_102`
- If multiple wafers are pasted, the workflow normalizes every value and filters CATTS rows against the full normalized wafer list.

### 2. Step 2 CATTS Download BKM (Critical)

To avoid downloading the wrong CATTS raw report, follow this exact two-step method:

1. In CATTS, go to `Extended report` -> `MRB PRT Data extract reports` -> `QueryUnitData_UsingWafer`.
2. Input the target IOE wafers as normalized `Lot7_WID3` values.
3. Download the IOE die-index report for all selected wafers.
4. In CATTS, go to `Query` -> `lot to unit integration`.
5. Input all IOE die indexes from the die-index report.
6. Manually select/type `ACW` and include exactly these two operations: `852060` and `216365`.
7. Download the CATTS raw Excel report and upload that file into the app.

Important:
- If step 1 is skipped, users can miss die indexes and produce incomplete ULT/CATTS raw data.
- If ACW operations are not explicitly set to `852060` and `216365`, the wrong report content may be downloaded.

### 3. Enter Filters in GUI
A pop-up window will appear asking for parameters:
-   **Lot IDs**: Enter a list of Lot IDs you want to query (one lot per line, supporting paste from Excel).
-   **Products**: Enter your product BOM identifier (e.g. `%8P%` or specific code like `8PXJ`).
-   **Time Window**: Select either a rolling lookback period (e.g. last 600 days) or click "Specific Range" to define MM-DD-YYYY dates.
-   **Click "Run Analysis"** to start the pipeline data fetch from the server.

### 4. Handle Any Missing Maps (New Feature!)
After querying the data, the tool scans the payload for the specific `DEVREVSTEP` BOM 4-digit product identifier (e.g., `8PXJ` or `8FCM`). 
If a product map does **not** already exist in the local library (`all_product_maps.json`):
1. A warning prompt will pop up alerting you that the geometry is missing.
2. Follow the prompt instructions: Go to `CATTS` -> `Extended report` -> `die index reports` -> input your lot and download the `example-map` excel sheet to your machine.
3. Close the instruction prompt and the Native File Browser will appear.
4. Select that downloaded `example-map file` (e.g. `.xlsx` or `.csv`). The application will then dynamically learn the shape of the new wafer map directly from the uploaded file and automatically add it permanently to the library for flawless future runs without asking you again!

### 5. Generated Artifacts
The application pipeline ultimately generates the following final deliverables directly in your current directory:
-   **`SDHMT die level data.csv`**: The raw database extraction mapped flatly.
-   **`wafer level rollup.xlsx`**: IB and FB pivots broken out strictly by Wafer bounds.
-   **`lot level rollup.xlsx`**: Top level aggregated die counts tracking unique "Wafer Counts" grouped flatly per Lot.
-   **`outputs/Final.xlsx`**: The canonical IOE workflow workbook containing `CATTS-cleaned`, `VID`, `WLA lots`, `VID to IOE&WLA`, `VID to WLA`, `WLA lots SDHMT`, and `AQUA class_7820` tabs.
-   **`IOE chipping MRB summary_YYYYMMDD.pptx`**: The complete IOE executive presentation bundle with summary/disposition plus SDHMT, Class, and combined wafer-map slides.

### 4. Step 3 and Step 4 Workbook Enrichment

Current Step 3 and Step 4 behavior writes all downstream-ready data into `outputs/Final.xlsx`.

Step 3 now writes these workflow tabs:
- `CATTS-cleaned`
- `VID`
- `WLA lots`
- `VID to IOE&WLA`
- `VID to WLA`

Step 3 also enriches `CATTS-cleaned` with these lookup columns:
- `WLA lot`
- `WLA wafer`
- `WLA die index`

Step 4 uses the Step 3 W-lot list to fetch XEUS SDHMT data and writes the result into `outputs/Final.xlsx` tab `WLA lots SDHMT`.

Important Step 4 matching rule:
- `CATTS-cleaned`.`WLA die index` is the lookup key.
- Step 4 writes `SDHMT IB` and `SDHMT FB` back into `CATTS-cleaned` by exact `WLA die index` match.
- The old `VISUAL_ID` to SDHMT lookup description is no longer correct for the IOE workflow.

### 5. AQUA Class Data Fetch

This repo includes a reusable AQUA utility for fetching Class `7820` data from the true VID list stored in `outputs/Final.xlsx` tab `VID` during Step 5 of the main workflow.

Important clone/setup note:
- Files under `domain-knowledge/wafer-map/` are local-only and are not pushed with the normal repo clone.
- A new user must reach out to the repo owner to get `domain-knowledge/wafer-map/ioe_wafer_map.json`.
- A new user must also reach out to the repo owner to get the BKM file `domain-knowledge/wafer-map/AQUA-fetch-guide.md`.
- A new user must create their own local `domain-knowledge/wafer-map/AQUA API Key.yaml` using their own AQUA user ID, API key, and environment.

What is required:
- AQUA user ID
- AQUA REST API key
- the local credentials file `domain-knowledge/wafer-map/AQUA API Key.yaml`
- `outputs/Final.xlsx` with true VID values stored in tab `VID`
- the bundled CA chain `utils/IntelChain.pem` for Python HTTPS verification

What was learned from the sample AQUA client:
- The GitHub reference `https://github.com/intel-sandbox/aqua-rest-api-client` was used to learn the host mapping and the request order: generate, poll, optionally inspect config, then execute.
- The sample client was only a reference. The final working utility in this repo still handles the environment-specific parts: proxy bypass, Intel CA bundle trust, UNC-style execute path, and recovery of the server-side ZIP when direct writeback fails.

Current reusable entry points:
- Utility module: `utils/aqua_client.py`
- Standalone CLI: `fetch_aqua_class_data.py`

Reason Step 5 remains explicitly gated:
- AQUA fetch depends on external network path stability.
- In unstable networks, Step 5 may return transient DNS/HTTP errors.
- The flow stops at Step 5 on failure and does not run Step 6.

Default workflow output:
- `outputs/Final.xlsx` with tab `AQUA class_7820`
- standalone cache workbook `outputs/AQUA class_7820.xlsx`

How it works now:
1. Read true VIDs from `outputs/Final.xlsx` tab `VID` in the workflow path.
2. If `outputs/AQUA class_7820.xlsx` already exists and its `Visual_ID` set exactly matches the current `VID` sheet, reuse that workbook instead of pulling AQUA again.
3. Otherwise create the AQUA HTTPS session using `utils/IntelChain.pem` as the CA bundle.
4. Build the AQUA Class `7820` request in memory.
5. Generate and poll the AQUA job.
6. Execute using a UNC-style temporary path.
7. If direct writeback fails, recover the server-side ZIP path from the AQUA job status message.
8. Extract the temporary tab-delimited result.
9. Write the final AQUA Class result into `outputs/Final.xlsx` tab `AQUA class_7820` and also save the standalone cache workbook `outputs/AQUA class_7820.xlsx`.

The raw AQUA `.txt` file is treated as temporary working data and is not kept as the normal final deliverable.

Example standalone command:

```powershell
"c:/Users/xiangy1/OneDrive - Intel Corporation/Desktop/.code/pocketflow-IOE-SDHMT-Class-wafermap-generator/.venv/Scripts/python.exe" fetch_aqua_class_data.py --credentials "domain-knowledge/wafer-map/AQUA API Key.yaml"
```

Workbook mode updates `outputs/Final.xlsx` in place. Use `--vid-csv` together with `--output` only when you intentionally want a separate CSV-driven AQUA export.

Best-known method for new users cloning this repo:
- Reach out to the repo owner and request the local-only files under `domain-knowledge/wafer-map/`, especially `ioe_wafer_map.json` and `AQUA-fetch-guide.md`.
- Keep your AQUA credentials local in `domain-knowledge/wafer-map/AQUA API Key.yaml`.
- Create `domain-knowledge/wafer-map/AQUA API Key.yaml` yourself using your own AQUA `user_id`, `api_key`, and `environment` values.
- Use the bundled CA chain at `utils/IntelChain.pem`.
- Use `outputs/Final.xlsx` tab `VID` as the default true-VID input source.
- Only use `--vid-csv` when you intentionally want a separate CSV-driven fetch.

Current local documentation:
- Local-only BKM guide: `domain-knowledge/wafer-map/AQUA-fetch-guide.md` and must be requested from the repo owner after clone.
- Local credentials file: `domain-knowledge/wafer-map/AQUA API Key.yaml` and must be created by each user with their own AQUA account information.

Default final workbook artifact for the workflow:
- `outputs/Final.xlsx`

### 6. IOE Chipping MRB Summary Reporting

Step 6 uses `outputs/Final.xlsx` sheet `CATTS-cleaned` after SDHMT and AQUA Class writeback to generate IOE wafer-map reporting and disposition outputs.

IOE map prerequisite:
- A fresh clone does not include `domain-knowledge/wafer-map/ioe_wafer_map.json`.
- A new user must request that local IOE wafer-map JSON from the repo owner before running the full IOE workflow.

Required Step 6 outputs:
- `IOE chipping MRB summary_YYYYMMDD.pptx`
- `{LOT7_WID3} MDK_YYYYMMDD.csv` for each wafer with `scrap` disposition

Required PPT structure:
- First slide must be the summary/title slide.
- Title must be `IOE chipping MRB summary`.
- Include current date and `PocketFlow Author: Yang1. Xiang`.
- The second slide summary table must highlight `LOT7_WID3` and `DISPO` in red bold text when `DISPO = scrap`.
- When `DISPO = scrap`, the displayed summary-table value must read `scrap - MDK file generated`.
- For each IOE `LOT7_WID3`, generate 3 slides:
    1. SDHMT result slide
    2. Class result slide
    3. SDHMT + Class combined result slide

Required wafer-map slide formatting:
- Show X and Y coordinate axes on each wafer map.
- Use readable integer tick spacing that adapts to the current IOE wafer-map bounds.
- Use visible grey background die cells for the full IOE map geometry.
- Render electrical results as center dots instead of full-cell fills.
- SDHMT `FB1591` uses a red dot, Class `FB1594` uses a bright purple dot, good dies use a tint-green dot, and other bins remain background-only grey.

Required fail metrics:
- SDHMT `FB1591` whole-wafer and bottom-half fail counts
- Class `FB1594` whole-wafer and bottom-half fail counts
- combined SDHMT `FB1591` + Class `FB1594` whole-wafer and bottom-half fail counts

Bottom-half rule:
- Y coordinate `0` or negative

Disposition logic:
- `test% = (total die quantity that has SDHMT or CLASS bin number) / 2400`
- `test% >= 70%` and combined bottom-half fail `>= 40` -> `scrap`
- `test% >= 70%` and combined bottom-half fail `< 40` -> `release`
- `test% < 70%` and combined bottom-half fail `>= 40` -> `scrap`
- `test% < 70%` and combined bottom-half fail `< 40` -> `Hold`

Combined-map precedence rule:
- If a die has both SDHMT and Class data, the combined map follows the Class result.
- If the die has both fail types, the Class `FB1594` purple dot wins.

MDK export rule:
- For any wafer with `DISPO = scrap`, create `{LOT7_WID3} MDK_YYYYMMDD.csv`.
- The CSV must contain only one column, `DIEINDEX_X_Y`.
- Values come from `outputs/Final.xlsx` `CATTS-cleaned` column `INTEL_DIE_INDEX` for rows with bottom-half Y coordinates.

Outputs folder retention:
- Keep `outputs/Final.xlsx` plus the dated final deliverables such as `IOE chipping MRB summary_YYYYMMDD.pptx` and `{LOT7_WID3} MDK_YYYYMMDD.csv`.
- Step 3 temporary CATTS extracts such as `filtered_catts_raw_*.xlsx` and `filtered_catts_summary_*.json` are removed automatically right after they are merged into `outputs/Final.xlsx`.
- `step6_temp` contents are removed automatically when Step 6 reporting completes.

## Project Structure

-   `main.py`: Entry point, invokes the pocketflow GUI wrapper logic.
-   `generate_reject_summary.py`: Standalone script generating the secondary Drill-down PPT with exact failure coordinates mapping.
-   `nodes.py`: Contains the discrete `PyUberNode`, `DataProcessingNode`, `LotLevelRollupNode`, and `ReportGenerationNode` pipeline states.
-   `flow.py`: Establishes the execution path topology.
-   `utils/reporting.py`: Engine for drawing Wafer Heatmaps (`matplotlib`), structuring OpenXML hyperlinks, formatting data colorations, and adapting rectangular 16:9 limits.
-   `config.yaml` / `query.sql` / `all_product_maps.json`: Source extraction geometries and setup configurations.
