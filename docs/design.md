# Design Doc: PyUber SQL Runner

> Please DON'T remove notes for AI

## Requirements

> Notes for AI: Keep it simple and clear.

1. User Story: As a user, I define a SQL query and a data source in a YAML file to extract data using PyUber and save it locally without writing code.
2. Input: A YAML configuration file containing `sql_query` and `data_source` (and optionally `output_path`, defaults to `output.csv`).
3. Processing: Execute the SQL query against the specified data source using the PyUber package.
4. Output: Save the query results to a local file (CSV or JSON) based on config.


## Flow Design

> Notes for AI:
> 1. Consider the design patterns of agent, map-reduce, rag, and workflow. Apply them if they fit.
> 2. Present a concise, high-level description of the workflow.

### Applicable Design Pattern:

Workflow: A linear pipeline to load configuration, fetch and aggregate data from multiple sources, save raw output, and perform post-processing analysis.

### Flow high-level Design:

1. **Fetch Data Node**: Loads configuration, user filters (GUI), iterates through specified data sources to execute SQL queries, and wrangles the aggregated results into a DataFrame.
2. **Save Output Node**: Writes the raw aggregated DataFrame to a file (CSV).
3. **Wafer Map Check Node**: Checks the extracted `DEVREVSTEP` BOM against the `all_product_maps.json` dictionary. If missing, prompts the user via GUI to upload an example map Excel file, parses it, and saves the new geometric map to the library.
4. **Data Processing Node**: Performs analysis (wafer level pivot table generation) on the data.
5. **Lot Level Rollup Node**: Generates lot-level aggregate tracking on the pivots.
6. **Report Generation Node**: Uses `reporting.py` to draw the mapped visual wafer graphics and generate the native 16:9 PowerPoint `SDHMT_Report.pptx`.
7. **Generate Reject Summary Node**: Scans explicit Interface Bin (IB) failures (excluding IB6 and non-fails) to draw specific drift mappings and coordinate labels on `SDHMT reject bin summary.pptx`.

```mermaid
flowchart LR
   fetch[Fetch Data] --> save[Save Output]
   save --> mapcheck[Wafer Map Check]
   mapcheck --> process[Data Processing]
   process --> lot[Lot Level Rollup]
   lot --> report[Report Generation]
   report --> reject[Generate Reject Summary]
```
## Utility Functions

> Notes for AI:
> 1. Understand the utility function definition thoroughly by reviewing the doc.
> 2. Include only the necessary utility functions, based on nodes in the flow.

1. **PyUber Client** (`utils/pyuber_client.py`)
   - *Input*: `query` (str), `data_source` (str)
   - *Output*: Query results (list of records)
   - *Necessity*: Wraps PyUber to handle connection and query execution.

2. **File IO** (`utils/file_io.py`)
   - *Input*: `filepath` (str), `data` (optional), `format` (csv/json)
   - *Output*: Parsed data (for read) or None (for write)
   - *Necessity*: Reads YAML config and writes output files.

3. **Data Wrangling** (`utils/data_wrangling.py`)
   - *Input*: Raw query results (list of dicts)
   - *Output*: pandas DataFrame
   - *Necessity*: Converts and cleans raw data into a structured DataFrame.

4. **Data Processing** (`utils/data_processing.py`)
   - *Input*: pandas DataFrame
   - *Output*: Processed DataFrame (Pivot Table)
   - *Necessity*: Performs specific data analysis tasks (e.g., replicating Excel Macros).

## Node Design

### Shared Store

> Notes for AI: Try to minimize data redundancy

The shared store structure is organized as follows:

```python
shared = {
   "config": { ... },       # Loaded configuration
   "df": pd.DataFrame,      # Aggregated raw data
   "pivot_df": pd.DataFrame # Processed analysis data
}
```

### Node Steps

> Notes for AI: Carefully decide whether to use Batch/Async Node/Flow.

1. FetchDataNode
   - *Purpose*: Load config, query multiple sources, and prepare data.
   - *Type*: Regular
   - *Steps*:
      - *prep*: Read `config_path`.
      - *exec*: 
         1. Load YAML config.
         2. Loop through `data_source` list.
         3. Call `execute_query` for each source.
         4. Call `wrangle_results` to create a DataFrame.
      - *post*: Store `df` and `config` in `shared`.

2. SaveOutputNode
   - *Purpose*: Persist raw results to a file.
   - *Type*: Regular
   - *Steps*:
      - *prep*: Retrieve `df` and output settings from `shared`.
      - *exec*: Write `df` to `output_path`.
      - *post*: Return "default".

3. DataProcessingNode
   - *Purpose*: Generate analysis reports (Pivot Table).
   - *Type*: Regular
   - *Steps*:
      - *prep*: Retrieve `df` from `shared`.
      - *exec*: Call `generate_pivot_table` and save the result to `pivot_analysis.csv`.
      - *post*: Store `pivot_df` in `shared`.

