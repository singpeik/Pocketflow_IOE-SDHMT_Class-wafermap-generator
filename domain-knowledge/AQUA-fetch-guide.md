# AQUA Fetch Guide

This note records the AQUA REST flow now packaged into the repo utility for Class `7820` fetches.

## What information is required

- AQUA environment: `AMR`
- AQUA user ID: your Intel user ID, for example `xiangy1`
- AQUA REST API key: keep it in `domain-knowledge/wafer-map/AQUA API Key.yaml`
- `VID.csv` containing the true VID values
- Final workbook target, default: `AQUA VID Class.xlsx`

Recommended local key file shape:

```yaml
aqua:
  environment: AMR
  user_id: YOUR_USER_ID
  api_key: YOUR_API_KEY
```

Anything under `domain-knowledge/wafer-map/` is ignored by git and should stay local-only.

## Did the GitHub sample client help?

Yes. The sample repo below was used as a reference for the request sequence and endpoint layout:

- `https://github.com/intel-sandbox/aqua-rest-api-client`

What was taken from that repo:

- host mapping for `AMR`, `QA`, and `DEV`
- the two-stage REST flow:
  1. generate query or miniquery
  2. poll job status
  3. optionally retrieve generated config
  4. execute query or miniquery
- required headers such as `X-Api-Key`
- expected input shape: `userId`, config `.txt`, and execute output path

What was not solved by the sample repo alone:

- which AMR path would actually work in this environment
- that local proxy variables had to be bypassed for successful calls
- that AQUA execute rejected a normal local path and required a UNC-style path
- that a failed writeback could still leave a usable ZIP on the server share

## Reusable repo entry points

- Utility module: `utils/aqua_client.py`
- Standalone script: `fetch_aqua_class_data.py`
- Flow integration: Step 5 `FetchClassDataNode`

## How the report is obtained now

The final working retrieval path was:

1. Read true VIDs from `VID.csv`.

2. Build the narrowed AQUA config in memory.
   - The utility limits the request to operation `7820`.
   - The utility limits the output to `FUNCTIONAL_BIN` and `INTERFACE_BIN`.

3. Call AQUA generate.
   - Host: `https://aqua-api.intel.com`
   - Use the AMR user ID and `X-Api-Key`.
   - Generate succeeded and returned a job ID.

4. Poll AQUA status until generate completed.

5. Call AQUA execute.
   - A plain local path failed.
   - AQUA required a network path, so a UNC-style path was used.

6. Poll execute status.
   - One execute path remained pending.
   - A `UnitsList` miniquery execute returned a failure message for direct writeback, but that same message exposed a server-side ZIP path where AQUA had already saved the result.

7. Copy the server ZIP back to a temporary local working folder and extract it.

8. Convert the extracted tab-delimited text into the final Excel workbook.
   - Final workbook: `AQUA VID Class.xlsx`

9. Remove the temporary raw AQUA files.
   - The raw `.txt` is not kept as the normal final output.

## Important environment notes

- Proxy bypass mattered.
  - Successful AMR calls required bypassing local proxy variables for the AQUA requests.
- Execute path mattered.
  - AQUA execute rejected a normal local filesystem path.
  - Use a UNC-style path for execute.
- Server ZIP recovery mattered.
  - If direct writeback fails, inspect the AQUA status message carefully.
  - The message may include a server-side ZIP path that can still be copied manually.

## Minimal repeatable fetch recipe

1. Put your current `user_id` and `api_key` in `domain-knowledge/wafer-map/AQUA API Key.yaml`.
2. Make sure `VID.csv` exists and contains the true VIDs.
3. Run `fetch_aqua_class_data.py` or the full flow.
4. Let the utility generate, poll, execute, recover the ZIP if needed, and write `AQUA VID Class.xlsx`.

## Example command

```powershell
"c:/Users/xiangy1/OneDrive - Intel Corporation/Desktop/.code/pocketflow-IOE-SDHMT-Class-wafermap-generator/.venv/Scripts/python.exe" fetch_aqua_class_data.py --vid-csv VID.csv --credentials "domain-knowledge/wafer-map/AQUA API Key.yaml" --output "AQUA VID Class.xlsx"
```