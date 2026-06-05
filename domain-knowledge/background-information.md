# Background Information

## App Purpose

This app fetches SDHMT test data and Class test data, then draws electrical test Interface Bin (IB) and Functional Bin (FB) results on an IOE wafer map.

## Overall Workflow

### Execution Policy Update (Stability)

To keep the pipeline stable, run order is explicitly split:
1. Run Step 1-4 first.
2. Run Step 5 AQUA Class fetch as a standalone process.
3. Only after Step 5 success is confirmed, run Step 6.

Reason for this split:
- Step 5 depends on external AQUA network path quality (DNS/proxy/routing).
- Travel or hotel Wi-Fi environments can cause transient 4XX/5XX or DNS errors.
- Separating Step 5 avoids Step 6 crash/failure cascades and allows Step 5 retry without rerunning Step 1-4.

### Step 0: Generate the IOE Wafer Map

Input source:
- `C:\Users\xiangy1\OneDrive - Intel Corporation\Desktop\.code\IOE MRB\IOE wafer map file.xlsx`

Goal:
- Build a reusable IOE wafer map from the die X/Y coordinates contained in the Excel file.

Background:
- The Excel file contains X/Y coordinates for 25 wafers.
- Only active dies appear in the file.
- Some die locations may be missing on a given wafer because those dies were rejected earlier.
- A missing die on one wafer does not mean that location is invalid for the IOE map.
- The IOE map should be derived by checking the active die X/Y coordinates across all 25 wafers and combining them into one complete reference wafer map.

Expected app behavior:
- Read all 25 wafers.
- Compare the active die X/Y coordinates across wafers.
- Infer the full IOE wafer layout from the union of valid active die locations.
- Create a base IOE wafer map that will later be used to draw electrical test results.

Important rule:
- Do not assume a missing X/Y location on one wafer should be excluded from the master IOE map.
- Use the combined evidence from all 25 wafers to construct the reference map.

### Step 1: Ask User for IOE Lot7_WID3 Wafer List

Goal:
- Ask the user which IOE wafer or wafer list they want to analyze.

Expected UI behavior:
- Pop up a multiline window that explains the acceptable input methods.
- The Step 1 window must accept:
  - one `Lot7_WID3` value
  - one `Lot8_WID3` value
  - multiple wafers pasted from an Excel column
  - multiple wafers separated by newline, tab, space, comma, or semicolon
- Example accepted inputs:
  - `C442Y19_017`
  - `C525Y9K0_102`
  - `C442Y19_017` and `C442Y19_018` pasted on separate lines

Definitions:
- `Lot7` = the first 7 digits of a lot number.
- `Lot8` = the first 8 digits of a lot number when the user copies the longer lot form.
- `WID3` = the 3-digit wafer ID inside that lot.
- `Lot7_WID3` identifies the wafer to analyze.

Normalization rules:
- If the user enters `Lot7_WID3`, keep it as-is after WID normalization.
- If the user enters `Lot8_WID3`, automatically convert it to `Lot7_WID3` by trimming the lot token to the first 7 characters.
  - Example: `C525Y9K0_102` becomes `C525Y9K_102`
- If the user pastes multiple values, normalize every input value to `Lot7_WID3` before filtering.

Manual user action required:
- The user must go to the CATTS UI and download the die index report for the IOE wafer they want to analyze.
- This is a manual step outside the app.
- The app needs the user-provided wafer list at this stage and normalizes the final selection to `Lot7_WID3` values internally.

### Step 2: Instruct User to Download and Upload CATTS Raw Report

Goal:
- Tell the user how to obtain the CATTS raw report, then allow them to upload it into the app.

Expected UI behavior:
- Pop up a second window with the instruction:
  - Step 2 BKM (required sequence):
    1. Go to CATTS -> Extended report -> MRB PRT Data extract reports -> QueryUnitData_UsingWafer.
    2. Input the IOE wafers with normalized Lot7_WID3 values.
    3. Download all IOE wafer die-index results.
    4. Go to CATTS -> Query -> lot to unit integration.
    5. Input all IOE die indexes from step 1.
    6. Select/type ACW and manually include exactly 2 operations: 852060 and 216365.
    7. Download the CATTS raw Excel report and upload it into the app.

Important BKM note:
- Users who skip the die-index report step or miss ACW operations 852060/216365 can download the wrong CATTS raw report.

Expected app behavior:
- After showing the instruction, allow the user to browse for and upload the CATTS raw Excel report.
- This uploaded file becomes the raw input file for later analysis steps.

Manual user action required:
- The user must manually use CATTS to obtain the report.
- The app does not generate the CATTS raw report itself.

### Step 3: Parse and Filter the CATTS Raw File

Example source file:
- `"C:\Users\xiangy1\OneDrive - Intel Corporation\Desktop\.code\pocketflow-IOE-SDHMT-Class-wafermap-generator\validation\C442Y19_017\CATTS-Query-input C442Y19_017 2431 dieindex.xlsx"`

Meaning of one row:
- One row represents one die on the IOE wafer.

## CATTS Raw File Column Meanings

### Core columns used by this app

- Column A: Fab lot number
  - The first 7 digits are the `Lot7`.

- Column B: Fab wafer ID3
  - This is the wafer ID portion of `Lot7_WID3`.

- Column C: X coordinate
  - Used later to draw the IOE electrical test map.

- Column D: Y coordinate
  - Used later to draw the IOE electrical test map.

- Column E: `Visual_ID` (`VID`)
  - This is a unique unit identifier used in backend processing.
  - It is important for fetching later test data.
  - Two kinds of values can appear in this column:

1. Fake VID
   - Example: `AJPHI801MME2_2_-3`
   - If the value contains `_`, treat it as a fake VID.
   - A fake VID means the die did not reach the backend process.
   - This fake VID is actually the WLA die index.
   - Use this fake VID (WLA die index) to get SDHMT data.

2. True VID
   - Values without the fake-VID pattern are true VIDs.
   - Use true VID values to fetch Class test data.

- Column F: INTEL_DIE_INDEX
if you sort column E with A to Z or Z to A order, you would for same 1 VID, there are 5 to 7 INTEL_DIE_INDEX under column F, this means inside 1 VID there are 5-7 dies or parts, at least 5 dies/parts inside this VID have INTEL_DIE_INDEX number. See 2 examples below: 1 VID has 7 die index at column F, another VID has 5 die index at column F. If you check the Column A=FAB_LOT & column B=FAB_WAFER, you would see the user input IOE wafer C442Y19_017 listed there, so TSEH80-17A0_12_-23 is die index that 1 die located at X=12, Y=-23 on IOE wafer C442Y19_017, you also can see column A=FAB_LOT & column B=FAB_WAFER has W5124330, WID=817, since this lot starts with W so we know AJPHI817MME6_4_-1 is WLA die index, and this die is from WLA lot W51243330 WID817. This is very important information because we will need to extract 1 VID's IOE die and WLA die index information at step3-2 later on.

FAB_LOT	FAB_WAFER	X_LOCATION	Y_LOCATION	VISUAL_ID	INTEL_DIE_INDEX
                U5WU799406119	AANFH008TEG0_46_35
                U5WU799406119	GG2WR839SEA5_23_-4
C442Y190	017	12	-23	U5WU799406119	TSEH80-17A0_12_-23
C444Y5DA	414	9	-10	U5WU799406119	TSLT94-14A2_9_-10
Q437E45A	123	-25	2	U5WU799406119	UBY921-23A4_-25_2
Q442E310	401	-12	-4	U5WU799406119	E1C844-01C3_-12_-4
W5124330	817	4	-1	U5WU799406119	AJPHI817MME6_4_-1

FAB_LOT	FAB_WAFER	X_LOCATION	Y_LOCATION	VISUAL_ID	INTEL_DIE_INDEX
C442Y190	017	-11	-17	AHMHH602MMD6_0_0	TSEH80-17A0_-11_-17
C445Y530	008	-6	3	AHMHH602MMD6_0_0	TSLU60-08C4_-6_3
Q445E1T0	705	9	6	AHMHH602MMD6_0_0	E1F447-05G1_9_6
Q448E320	704	44	7	AHMHH602MMD6_0_0	UCW117-04B1_44_7
W5141450	602	0	0	AHMHH602MMD6_0_0	AHMHH602MMD6_0_0


- Columns G to M:
  - Not used for this app workflow.

- Column N: `LOT_AT_216365`
  - Contains WLA lot numbers.
  - These lot numbers start with `W`.
  - This information is critical because the WLA lot numbers are needed later to fetch SDHMT data.

- Optional column: `LOT_AT_852060`
  - Some user input files may also contain this column.
  - The contents are also WLA lot numbers that start with `W`.
  - These values are also needed for later SDHMT data fetches.

- Columns O to P:
  - Not used for this app workflow.

Step 3-1: 
filter CATTS raw file user input at step2 to find true VID and fake VID
- Filter the uploaded CATTS raw file so that only rows matching the user-input wafer list remain.

Filtering rules:
- Column A contains the fab lot number.
- The first 7 digits of the fab lot number are the `Lot7`.
- Column B contains the fab wafer ID3.
- Compose `Lot7_WID3` from Column A and Column B.
  - Example: Column A lot number = `C442Y190`, Column B = `017`, then `Lot7_WID3` = `C442Y19_017`.
- Keep only rows where `Lot7_WID3` matches any normalized wafer in the user input list.
- Keep only these columns in the cleaned CATTS output:
  - `FAB_LOT`
  - `FAB_WAFER`
  - `X_LOCATION`
  - `Y_LOCATION`
  - `VISUAL_ID`
  - `INTEL_DIE_INDEX`
  - `SS_ID`
  - `LOT_AT_1204`
  - `LOT_AT_216365`
  - `LOT_AT_852060`
- Save the filtered rows and selected columns into `outputs/Final.xlsx`.
  - Tab name: `CATTS-cleaned`
- Extract the true VIDs from `VISUAL_ID` and save them into `outputs/Final.xlsx` tab `VID`.
- Extract the W lot numbers from `LOT_AT_216365` and `LOT_AT_852060`, gather them together, and convert them into `Lot7%` format.
  - Example: `W5124330` becomes `W512433%`
- Add those W lot7% values into a new tab in `outputs/Final.xlsx`.
  - Tab name: `WLA lots`

Step 3-2
use user input CATTS raw from step2 to find each VID's IOE & WLA fab lot, wafer, X, Y and INTEL DIE INDEX.
Sort CATTS Raw file column E "VISUAL_ID" with A to Z or Z to A order, after that you will see 1 same VID number has 5-7 different rows, this means 1 VID includes 5-7 dies/parts, each row for this VID described this die fab lot, fab wafer, X, Y and die index. I want you only keep IOE die and WLA die rows information. IOE lot/wafer you can tell from user's input, WLA row you can tell by the FAB_LOT that starts with "W".
Example, for VID below:
FAB_LOT	FAB_WAFER	X_LOCATION	Y_LOCATION	VISUAL_ID	INTEL_DIE_INDEX
C442Y190	017	-11	-17	AHMHH602MMD6_0_0	TSEH80-17A0_-11_-17
C445Y530	008	-6	3	AHMHH602MMD6_0_0	TSLU60-08C4_-6_3
Q445E1T0	705	9	6	AHMHH602MMD6_0_0	E1F447-05G1_9_6
Q448E320	704	44	7	AHMHH602MMD6_0_0	UCW117-04B1_44_7
W5141450	602	0	0	AHMHH602MMD6_0_0	AHMHH602MMD6_0_0

you should only keep 2 rows: IOE row and WLA row, like below
FAB_LOT	FAB_WAFER	X_LOCATION	Y_LOCATION	VISUAL_ID	INTEL_DIE_INDEX
C442Y190	017	-11	-17	AHMHH602MMD6_0_0	TSEH80-17A0_-11_-17
W5141450	602	0	0	AHMHH602MMD6_0_0	AHMHH602MMD6_0_0

another example, for VID below:
FAB_LOT	FAB_WAFER	X_LOCATION	Y_LOCATION	VISUAL_ID	INTEL_DIE_INDEX
                U5WU799406119	AANFH008TEG0_46_35
                U5WU799406119	GG2WR839SEA5_23_-4
C442Y190	017	12	-23	U5WU799406119	TSEH80-17A0_12_-23
C444Y5DA	414	9	-10	U5WU799406119	TSLT94-14A2_9_-10
Q437E45A	123	-25	2	U5WU799406119	UBY921-23A4_-25_2
Q442E310	401	-12	-4	U5WU799406119	E1C844-01C3_-12_-4
W5124330	817	4	-1	U5WU799406119	AJPHI817MME6_4_-1

you should only keep 2 rows, IOE and WLA rows, see below
FAB_LOT	FAB_WAFER	X_LOCATION	Y_LOCATION	VISUAL_ID	INTEL_DIE_INDEX
C442Y190	017	12	-23	U5WU799406119	TSEH80-17A0_12_-23
W5124330	817	4	-1	U5WU799406119	AJPHI817MME6_4_-1

I wnat you check every VID in CATTS raw file column E, only keep IOE row and WLA row for each VID, column only need to keep column A,B,C,D,E,F,J,M. After that input into "Final.xlsx" tab name "VID to IOE&WLA". 
Then copy "VID to IOE&WLA" into a new tab "VID to WLA", only keep rows that "FAB_LOT" starts with "W" (means only keep WLA rows).
After that I want you create 3 columns in "CATTS-cleaned" tab: "WLA lot", "WLA wafer", "WLA die index", do VLOOKUP at "CATTS-cleaned" tab, if "CATTS-cleaned" column E VISUAL_ID is identical to "VID to WLA" tab "VISUAL_ID", write "VID to WLA" Column A=FAB_LOT, column B=FAB_WAFER, column F=INTEL_DIE_INDEX values into "CATTS-cleaned" 3 new column "WLA lot", "WLA wafer", "WLA die index" respectively. Later on, we will use those 3 new columns as filters for SDHMT data sorting.

## Data Usage Rules for Later Steps

### IOE map drawing inputs

The "CATTS-cleaned" tab in "Final.xlsx" are needed for IOE electrical test map drawing:
- X coordinate from Column C
- Y coordinate from Column D
- The filtered wafer rows matching the user-selected normalized `Lot7_WID3` wafer list

### Class test data lookup

Use true VIDs from "VID" tab in "Final.xlsx" to fetch Class test data at step5.

### SDHMT data lookup

Use "CATTS-cleaned" tab "WLA die index" column as identifier to find SDHMT tested data at step4.

Also collect all WLA lot numbers that start with `W` from:
- `LOT_AT_216365`
- `LOT_AT_852060` when present

These WLA lot numbers will be used to fetch SDHMT data from the XEUS database through PyUber. the WLA lot number show up in "LOT_AT_216365" and "LOT_AT_852060" usually has 8 digits, e.g. W5124330, please change it to LOT7%=W512433%, this will be the input lot7% for SDHMT data fetch through PyUber.

### Step 4: SDHMT Data Fetch for IOE Die

Goal:
- Fetch SDHMT die-level data from XEUS through PyUber using the W lot7% list from Step 3.

Query inputs:
- Lot ID input = the W lot list from Step 3 in `Lot7%` format. see the W lots list in "WLA lots" tab in "Final.xlsx"
- Product input keeps the default value: `%8P%`
- Time window keeps the default value: last `600` days.

Expected SDHMT raw output behavior:
- Do not keep a standalone `WLA lots SDHMT.xlsx` as the normal workflow output.
- One row represents one die.

Expected SDHMT raw columns used by this app:
- Column A: `LOT`
  - This is the 9-digit lot ID.
  - It has the same first 7 digits as the Step 3 input lot7%.
- Column H: `WAFER_ID`
  - Same as the 3-digit wafer ID.
- Column K: `SORT_WAFER_ID`
  - Same as the 3-digit wafer ID.
- Column J: `WAFER_SCRIBE`
  - This is the 12-digit long wafer ID.
- Column L: `SORT_X`
  - X coordinate.
- Column M: `SORT_Y`
  - Y coordinate.
- Column N: `INTERFACE_BIN`
  - SDHMT test IB result.
- Column O: `FUNCTIONAL_BIN`
  - SDHMT test FB result.

Required SDHMT post-processing:
- Create a new column in the Step 4 SDHMT result with header `WLA die index`.
- Compose `WLA die index` using this format:
  - `LongWaferID_X_Y`
  - Example: `AJPHI823MMH0_-7_-1`
- This `WLA die index` is the same identifier as the fake VID under the CATTS raw `VISUAL_ID` column. 
This "WLA die index" is also the same identifier as the "WLA die index" under "CATTS-cleaned" tab in step 3-2, this is WLA die index(unique identifier for WLA die).
- Add the updated `WLA lots SDHMT` data into `outputs/Final.xlsx`.
  - Tab name: `WLA lots SDHMT`

Required lookup into `CATTS-cleaned`:
- Create 2 new columns in `CATTS-cleaned`:
  - `SDHMT IB`
  - `SDHMT FB`
- Match `CATTS-cleaned`.`WLA die index` to `WLA lots SDHMT`.`WLA die index`.
- If the values are identical, write:
  - `INTERFACE_BIN` into `SDHMT IB`
  - `FUNCTIONAL_BIN` into `SDHMT FB`

### Step 5: AQUA API Fetch for Class Test Data

Goal:
- Fetch Class Hot test data from AQUA using the true VID list in `outputs/Final.xlsx` tab `VID`, limited to operation `7820`, then add the final reviewable data into `outputs/Final.xlsx` tab `AQUA class_7820`. Also create a standalone excel file called "AQUA class_7820" in outputs folder, "AQUA class_7820" is the exactly copy of "AQUA class_7820" tab in "Final.xlsx". The reason I want to keep the standalone "AQUA class_7820" is to prevent unnecessary AQUA data pull from database again and again, usually the VID from step3 is straight forward and wouldn't change, the Class data fetch from AQUA database through AQUA REST API just need 1 time fetch is good enough as long as no VID change, in case user encounter some problems(but no VID change) and need repeat to run main.py, we can just use the standalone "AQUA class_7820" file in outputs folder instead of repeating fetch data from AQUA.

Operational requirement:
- Step 5 must run as standalone (`fetch_aqua_class_data.py`) and must be confirmed successful before Step 6 starts.
- If Step 5 fails due to transient network/API issues, rerun Step 5 only after network stabilizes; do not proceed to Step 6.

Step 5 input:
- `outputs/Final.xlsx` tab `VID` from Step 3
  - This sheet contains only true VID values.
- Local AQUA credential file:
  - `domain-knowledge/wafer-map/AQUA API Key.yaml`
  - It contains:
    - AQUA environment
    - AQUA user ID
    - AQUA REST API key
- Local CA bundle used by Python HTTPS verification:
  - `utils/IntelChain.pem`

Expected AQUA query scope:
- Use only true VID values from `Final.xlsx` tab `VID`.
- Use only Class data under operation `7820`.
- Fetch only these result fields for the final workbook:
  - `FUNCTIONAL_BIN`
  - `INTERFACE_BIN`

Expected app behavior:
- Build the AQUA Class fetch request from `Final.xlsx` tab `VID` automatically.
- Use the AQUA REST API, not MIDAS and not PyUber, for Step 5.
- Use the local AQUA credentials YAML file to authenticate.
- Use `utils/IntelChain.pem` as the CA bundle for AQUA HTTPS verification.
- Submit the generate request to AQUA.
- Poll AQUA job status until ready.
- Execute the AQUA request.
- If AQUA direct writeback fails but AQUA exposes a server ZIP path in the job message, recover that ZIP automatically.
- Convert the AQUA returned tab-delimited data into the final Excel workbook.
- Save the final Step 5 output into `outputs/Final.xlsx` tab:
  - `AQUA class_7820`
  also save a standalone "AQUA class_7820.xlsx" in outputs folder.
- Reuse the standalone `outputs/AQUA class_7820.xlsx` only when its `Visual_ID` set exactly matches the current `outputs/Final.xlsx` `VID` sheet. If the VID set changed, fetch AQUA again and refresh both the workbook tab and the standalone cache file.
- Open `outputs/Final.xlsx` tab `CATTS-cleaned` and create 2 new columns:
  - `Class IB`
  - `Class FB`
- Match `CATTS-cleaned`.`VISUAL_ID` to `Final.xlsx`.`AQUA class_7820`.`Visual_ID`.
- If the values are identical, write:
  - `Unit_Interface_Bin` into `Class IB`
  - `Unit_Functional_Bin` into `Class FB`

Expected Step 5 final output:
- `outputs/Final.xlsx` with `AQUA class_7820` tab added.
  -standalone "AQUA class_7820.xlsx" in outputs folder
  - The raw AQUA `.txt` data is temporary working data and should not be treated as the normal final output.

Expected Step 5 workbook content:
- One row per returned Class `7820` unit record.
- Include at least these columns when present in AQUA output:
  - `Visual_ID`
  - `Lot`
  - `Sort_Lot`
  - `Sort_Wafer_ID`
  - `Sort_X`
  - `Sort_Y`
  - `Operation`
  - `SubFlowStep`
  - `Unit_Functional_Bin`
  - `Unit_Interface_Bin`
  - `Unit_Good_Bad_Flag`
  - `Start_Date_Time`
  - `End_Date_Time`
  - `Program_Name`
  - `Testing_Entity`
  - `Package`

Important rule:
- Step 5 must use only true VIDs from `Final.xlsx` tab `VID`.
- Step 5 must not use fake VIDs.
- Step 5 must not reuse the fake-VID `WLA die index` SDHMT matching logic.
- Step 5 Class-bin lookup must use exact `VISUAL_ID` matching between `CATTS-cleaned` and the AQUA workbook.
- Step 5 must not depend on the Python default trust store alone for AQUA TLS in this repo environment; use the repo CA bundle.

### Step 6: IOE Visualization, Reporting, and Disposition

Goal:
- Use `outputs/Final.xlsx` sheet `CATTS-cleaned` to generate IOE wafer-map visualizations, an `IOE chipping MRB summary_YYYYMMDD.pptx` PowerPoint, and `{LOT7_WID3} MDK_YYYYMMDD.csv` files for wafers with `scrap` disposition.

Step 6 input:
- `outputs/Final.xlsx` tab `CATTS-cleaned`
- The reusable IOE wafer map from Step 0
- The user-selected normalized `Lot7_WID3` wafer list from Step 1

Important counting rules:
- For SDHMT results, only `IB1` or `FB1xx` are test-good dies.
- For Class results, only `IB1` or `FB1xx` are test-good dies.
- `IB` means `INTERFACE_BIN` and must be 1 to 2 digits.
- `FB` means `FUNCTIONAL_BIN` and must be 3 to 4 digits.
- `FB` is always a sub-category of `IB`.
  - For a 3-digit `FB`, the parent `IB` is the first digit.
  - For a 4-digit `FB`, the parent `IB` is the first two digits.
  - Therefore `IB1`, `FB101`, and `FB144` are all good bin1 dies.
- `Bottom half of IOE wafer` means dies where Y coordinate is `0` or a negative number.
- Every wafer map must show the full IOE geometry as visible grey background die cells.
- Electrical results must be drawn as center dots instead of filling the full die cell.
- For the SDHMT wafer map, `FB1591` must be a red dot, good dies must be tint-green dots, and all other dies must stay background-only grey.
- For the Class wafer map, `FB1594` must be a bright-purple dot, good dies must be tint-green dots, and all other dies must stay background-only grey.
- For the combined wafer map, `FB1591` must be a red dot, `FB1594` must be a bright-purple dot, good dies must be tint-green dots, and all other dies must stay background-only grey.
- If the same die has both SDHMT and Class fail bins, the combined map must show the Class fail color.
- If `Class IB` and `Class FB` are both empty in `Final.xlsx`, that die must be grey on the Class map.
- If `SDHMT IB` and `SDHMT FB` are both empty in `Final.xlsx`, that die must be grey on the SDHMT map.

Required PowerPoint title page:
- This title page must be the first slide.
- Title: `IOE chipping MRB summary`
- Subtitle/content must include:
  - `report generated by PocketFlow as of today's date`
  - `PocketFlow Author: Yang1. Xiang`
- The date must always use the current run date, not a fixed date.

Required PowerPoint summary page:
- This summary page must be the second slide.
- Title: `IOE chipping MRB summary`
- Do not include the `report generated by PocketFlow...` subtitle on the summary page.
- The summary table must use these headers:
  - `LOT7_WID3`
  - `SDHMT FB1591 whole wafer`
  - `SDHMT FB1591 bottom`
  - `Class FB1594 whole wafer`
  - `Class FB1594 bottom`
  - `SDHMT+CLASS FB159x whole`
  - `SDHMT+CLASS FB159x bottom`
  - `Test %`
  - `DISPO`
- The summary table font must be large enough to be readable and currently uses page-optimized 14pt content text.
- If `DISPO = scrap`, highlight the `LOT7_WID3` cell and the `DISPO` cell in red bold text.
- If `DISPO = scrap`, the displayed `DISPO` text on the summary page must read `scrap - MDK file generated`.

Required per-wafer detailed slides:
- Repeat the 3-slide IOE wafer-map set for every single IOE `Lot7_WID3` user input from Step 1.
- Every wafer map must show visible X and Y coordinate axes.
- Axis tick spacing should adapt to the actual wafer-map coordinate range so the labels remain readable.

Slide 3 requirements:
- Title format: `IOE {LOT7_WID3} SDHMT result`
- Draw 1 IOE wafer SDHMT map.
- Do not show bin numbers inside die cells.
- Put the legend beside the map.
- At the bottom of the slide, list:
  - how many dies failed SDHMT `FB1591` on the whole wafer
  - how many dies failed SDHMT `FB1591` on the bottom half of the IOE wafer

Slide 4 requirements:
- Title format: `IOE {LOT7_WID3} Class result`
- Draw 1 IOE wafer Class map.
- Do not show bin numbers inside die cells.
- Put the legend beside the map.
- At the bottom of the slide, list:
  - how many dies failed Class `FB1594` on the whole wafer
  - how many dies failed Class `FB1594` on the bottom half of the IOE wafer

Slide 5 requirements:
- Title format: `IOE {LOT7_WID3} SDHMT+Class result`
- Draw 1 IOE wafer combined SDHMT + Class map.
- Do not show bin numbers inside die cells.
- Put the legend beside the map.
- On the bottom of the slide, list:
  - how many dies failed at SDHMT `FB1591` + Class `FB1594`
  - how many dies failed at SDHMT `FB1591` + Class `FB1594` on the bottom half of the IOE wafer
- The bottom-half combined fail count is the joint Step 6 combined failure count for Y `<= 0`, not a separate unrelated metric.

Required summary slide table:
- This summary slide must be the second slide in the PPT.
- The summary table must list, for every IOE `LOT7_WID3` user input:
  - IOE `LOT7_WID3`put hyper link here to direct jump to wafer map slide(SDHMT map)
  - SDHMT `FB1591` fail count on the whole wafer
  - SDHMT `FB1591` fail count on the bottom half
  - Class `FB1594` fail count on the whole wafer
  - Class `FB1594` fail count on the bottom half
  - SDHMT `FB1591` + Class `FB1594` fail count on the whole wafer
  - SDHMT `FB1591` + Class `FB1594` fail count on the bottom half
  - total electrical test rate `(SDHMT + Class)`
  - disposition result `DISPO`

Electrical test rate formula:
- `test% = (total die quantity that tested by SDHMT or Class or both) / 2400`
How to identify which die had SDHMT tested? Check "CATTS-cleaned" tab, "SDHMT IB" column, if there is number(except 6) in cell, that means this IOE die got SDHMT tested. if no SDHMT tested, it would show as "6" or blank.
How to identify which die had Class tested? Check "CATTS-cleaned" tab, "Class IB" column, if there is number, that means this IOE die got Class tested. if no Class tested, it would show as blank.
for IOE die, you can use "CATTS-cleaned" tab "VISUAL_ID" in column E or "INTEL_DIE_INDEX" in column F as IOE die unique identifier, be aware of that 1 IOE die only can be count 1 time. For example, 1 IOE die had both SDHMT and Class tested, you should only count it as 1 time for overall IOE wafer test% calculation. for example, one IOE die only has SDHMT tested, this die is "tested" and count as 1, another IOE die only has Class tested(SDHMT cell is "6" or blank), this die is "tested" and count as 1, 3rd IOE die has both SDHMT and Class tested, this die is "tested" and should only count as 1, 4th IOE die didn't have SDHMT and Class tested, this die is untested and should not count. Finally, you sum all tested dies count together and get the tested total qty, this total tested qty / 2400 =IOE wafer test%.

For PPT wafer map visualization, please follow the rule: use "CATTS-cleaned" column C(X_LOCATION) and D(Y_LOCATION) as IOE die X and Y coordinates, use the step0 IOE map for drawing, render the full IOE geometry as visible grey background die cells, and draw electrical results as center dots instead of filling each die cell. For the SDHMT map, only use "CATTS-cleaned" "SDHMT IB" & "SDHMT FB" to identify the dot color(FB1591 red dot, IB1/FB101/FB144 tint-green dot, others no dot). For the Class map, only use "CATTS-cleaned" "Class IB" & "Class FB" to identify the dot color(FB1594 bright-purple dot, IB1/FB101/FB144 tint-green dot, others no dot). For the SDHMT + Class combined map, if the IOE die only has SDHMT tested, use SDHMT value and criteria to define the dot color, if the IOE die only has Class tested, follow Class value/criteria for the dot color, if the IOE die has both SDHMT and Class tested, always use Class value/criteria for the dot color.

Disposition criteria:
1. If 1 IOE wafer `test% >= 70%` and `SDHMT FB1591 + CLASS FB1594 bottom half fail >= 40`, `DISPO = scrap`
2. If 1 IOE wafer `test% >= 70%` and `SDHMT FB1591 + CLASS FB1594 bottom half fail < 40`, `DISPO = release`
3. If 1 IOE wafer `test% < 70%` and `SDHMT FB1591 + CLASS FB1594 bottom half fail >= 40`, `DISPO = scrap`
4. If 1 IOE wafer `test% < 70%` and `SDHMT FB1591 + CLASS FB1594 bottom half fail < 40`, `DISPO = Hold`

Required MDK.csv output when `DISPO = scrap`:
- Once 1 IOE `LOT7_WID3` has `DISPO = scrap`, generate `{LOT7_WID3} MDK_YYYYMMDD.csv`.
- This CSV must contain only 1 column:
  - Column A header = `DIEINDEX_X_Y`
- Its contents must come from `outputs/Final.xlsx` tab `CATTS-cleaned` column F:`INTEL_DIE_INDEX`.
- Only include rows for the `scrap` wafer where the Y coordinate is `0` or a negative number.
- The Y coordinate must be parsed from the `INTEL_DIE_INDEX` format.
  - Example: `TSEH80-17A0_4_-46`
  - The value after the second `_` is the Y coordinate.

## VID SPEC

The content of this section is mandatory and must be enforced in the `.py` implementation.

1. **Fake VID definition**
  - A fake VID is a `VISUAL_ID` value that contains `_`.
  - A fake VID is not a backend true VID.
  - A fake VID is the same identifier as the WLA die index.
  - Example: `AJPHI801MME2_2_-3`

2. **Fake VID usage**
  - Fake VID must be used only for SDHMT lookup.
  - Fake VID must be matched exactly against `WLA die index`.
  - If `CATTS-cleaned`.`WLA die index` equals `WLA lots SDHMT`.`WLA die index`, then:
    - `INTERFACE_BIN` must populate `SDHMT IB`
    - `FUNCTIONAL_BIN` must populate `SDHMT FB`

3. **True VID definition**
  - A true VID is a `VISUAL_ID` value that does not contain `_`.
  - A true VID is the backend unit identifier used for Class data fetch.

4. **True VID usage**
  - True VID must be extracted from the selected wafer rows and written to `outputs/Final.xlsx` tab `VID`.
  - `outputs/Final.xlsx` tab `VID` is the required input list for Class data fetch.
  - True VID must not be used as the lookup key for SDHMT `WLA die index` matching.

5. **Mandatory code enforcement**
  - Any Python implementation that classifies `VISUAL_ID` values must enforce the fake-VID versus true-VID split exactly as defined above.
  - Any Python implementation that populates `SDHMT IB` and `SDHMT FB` must use only fake VID exact matching to `WLA die index`.
  - Any Python implementation that prepares Class-fetch inputs must use only true VID values.
  - Violating this section is a bug and must be treated as a spec regression.

## Key Constraints

- Step 1 and Step 2 are manual CATTS operations performed by the user.
- The app must guide the user through those steps, but the app does not perform CATTS report generation itself.
- The app must filter the CATTS raw file using the user-selected normalized `Lot7_WID3` wafer list.
- The app must preserve X/Y, VID, fake VID, IOE die index, and W lot information for downstream SDHMT and Class test analysis.