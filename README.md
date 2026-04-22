# PyUber Automated Data Analysis & Wafer Map Reporting Pipeline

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

### 1. Run the Application
Execute the main script from your terminal:
```bash
python main.py
```

### 2. Enter Filters in GUI
A pop-up window will appear asking for parameters:
-   **Lot IDs**: Enter a list of Lot IDs you want to query (one lot per line, supporting paste from Excel).
-   **Products**: Enter your product BOM identifier (e.g. `%8P%` or specific code like `8PXJ`).
-   **Time Window**: Select either a rolling lookback period (e.g. last 600 days) or click "Specific Range" to define MM-DD-YYYY dates.
-   **Click "Run Analysis"** to start the pipeline data fetch from the server.

### 3. Handle Any Missing Maps (New Feature!)
After querying the data, the tool scans the payload for the specific `DEVREVSTEP` BOM 4-digit product identifier (e.g., `8PXJ` or `8FCM`). 
If a product map does **not** already exist in the local library (`all_product_maps.json`):
1. A warning prompt will pop up alerting you that the geometry is missing.
2. Follow the prompt instructions: Go to `CATTS` -> `Extended report` -> `die index reports` -> input your lot and download the `example-map` excel sheet to your machine.
3. Close the instruction prompt and the Native File Browser will appear.
4. Select that downloaded `example-map file` (e.g. `.xlsx` or `.csv`). The application will then dynamically learn the shape of the new wafer map directly from the uploaded file and automatically add it permanently to the library for flawless future runs without asking you again!

### 4. Generated Artifacts
The application pipeline ultimately generates the following final deliverables directly in your current directory:
-   **`SDHMT die level data.csv`**: The raw database extraction mapped flatly.
-   **`wafer level rollup.xlsx`**: IB and FB pivots broken out strictly by Wafer bounds.
-   **`lot level rollup.xlsx`**: Top level aggregated die counts tracking unique "Wafer Counts" grouped flatly per Lot.
-   **`SDHMT_Report.pptx`**: The complete executive presentation bundle displaying the heatmaps and slide-indexed data tables natively in 16:9 format.
-   **`SDHMT reject bin summary.pptx`**: The Fail Bin Summary PPT. A deep-dive 16:9 presentation focusing exclusively on maps with specified Interface Bin (IB) fails (Excludes `FB9301` false positives), listing the physical X,Y defect coordinates.

## Project Structure

-   `main.py`: Entry point, invokes the pocketflow GUI wrapper logic.
-   `generate_reject_summary.py`: Standalone script generating the secondary Drill-down PPT with exact failure coordinates mapping.
-   `nodes.py`: Contains the discrete `PyUberNode`, `DataProcessingNode`, `LotLevelRollupNode`, and `ReportGenerationNode` pipeline states.
-   `flow.py`: Establishes the execution path topology.
-   `utils/reporting.py`: Engine for drawing Wafer Heatmaps (`matplotlib`), structuring OpenXML hyperlinks, formatting data colorations, and adapting rectangular 16:9 limits.
-   `config.yaml` / `query.sql` / `all_product_maps.json`: Source extraction geometries and setup configurations.
