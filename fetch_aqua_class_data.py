import argparse
from pathlib import Path

from utils.aqua_client import (
    DEFAULT_AQUA_CREDENTIALS_PATH,
    DEFAULT_AQUA_OUTPUT_PATH,
    fetch_aqua_class_7820_from_workbook_vid_sheet,
    fetch_aqua_class_7820_from_vid_csv,
    load_cached_aqua_result_workbook,
    save_aqua_result_workbook,
)
from utils.ioe_workflow import AQUA_CLASS_SHEET
from utils.ioe_workflow import add_date_stamp_to_path, DEFAULT_FINAL_WORKBOOK, DEFAULT_VID_OUTPUT, VID_SHEET


def main():
    parser = argparse.ArgumentParser(
        description="Fetch AQUA Class 7820 data from either outputs/Final.xlsx VID sheet or an explicit VID.csv"
    )
    parser.add_argument(
        "--vid-csv",
        default=None,
        help="Optional path to a VID.csv file containing true VID values; if omitted, the script uses outputs/Final.xlsx",
    )
    parser.add_argument(
        "--workbook",
        default=str(DEFAULT_FINAL_WORKBOOK),
        help="Path to the workflow workbook containing the VID sheet",
    )
    parser.add_argument(
        "--vid-sheet",
        default=VID_SHEET,
        help="Workbook sheet name containing the true VID list",
    )
    parser.add_argument(
        "--credentials",
        default=str(DEFAULT_AQUA_CREDENTIALS_PATH),
        help="Path to the AQUA API Key YAML file",
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_AQUA_OUTPUT_PATH),
        help="Path to the final AQUA Class workbook",
    )
    parser.add_argument(
        "--vid-limit",
        type=int,
        default=None,
        help="Optional limit for the number of true VIDs sent to AQUA",
    )
    args = parser.parse_args()
    args.output = str(add_date_stamp_to_path(args.output))

    vid_csv_path = Path(args.vid_csv) if args.vid_csv else None
    workbook_path = Path(args.workbook)

    if vid_csv_path is not None:
        result = fetch_aqua_class_7820_from_vid_csv(
            vid_csv_path=vid_csv_path,
            credentials_path=args.credentials,
            output_path=args.output,
            vid_limit=args.vid_limit,
        )
        result["output_path"] = save_aqua_result_workbook(
            result["result_df"],
            output_path=args.output,
            sheet_name=AQUA_CLASS_SHEET,
        )
        result["source"] = "aqua"
        source_desc = str(vid_csv_path)
    elif workbook_path.exists():
        result = load_cached_aqua_result_workbook(
            final_workbook_path=workbook_path,
            cache_workbook_path=args.output,
            vid_sheet_name=args.vid_sheet,
            cache_sheet_name=AQUA_CLASS_SHEET,
            vid_limit=args.vid_limit,
        )
        if result is None:
            result = fetch_aqua_class_7820_from_workbook_vid_sheet(
                final_workbook_path=workbook_path,
                vid_sheet_name=args.vid_sheet,
                credentials_path=args.credentials,
                vid_limit=args.vid_limit,
            )
            result["source"] = "aqua"
        else:
            result["source"] = "cache"

        source_desc = f"{workbook_path} [{args.vid_sheet}]"
        result["output_path"] = save_aqua_result_workbook(
            result["result_df"],
            output_path=args.output,
            sheet_name=AQUA_CLASS_SHEET,
        )
        output_desc = result["output_path"]
    else:
        raise FileNotFoundError(
            f"Neither VID.csv nor workbook source is available. Looked for workbook: {workbook_path}"
        )

    if vid_csv_path is not None:
        output_desc = result["output_path"]

    print(
        f"AQUA Class 7820 fetch completed for {result['vid_count']} VIDs. "
        f"Rows written: {result['row_count']}. "
        f"Source type: {result.get('source', 'aqua')}. "
        f"Source: {source_desc}. "
        f"Workbook: {output_desc}"
    )


if __name__ == "__main__":
    main()