import argparse

from utils.aqua_client import (
    DEFAULT_AQUA_CREDENTIALS_PATH,
    DEFAULT_AQUA_OUTPUT_PATH,
    fetch_aqua_class_7820_from_vid_csv,
)
from utils.ioe_workflow import DEFAULT_VID_OUTPUT


def main():
    parser = argparse.ArgumentParser(description="Fetch AQUA Class 7820 data from VID.csv")
    parser.add_argument(
        "--vid-csv",
        default=str(DEFAULT_VID_OUTPUT),
        help="Path to the VID.csv file containing true VID values",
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

    result = fetch_aqua_class_7820_from_vid_csv(
        vid_csv_path=args.vid_csv,
        credentials_path=args.credentials,
        output_path=args.output,
        vid_limit=args.vid_limit,
    )

    print(
        f"AQUA Class 7820 fetch completed for {result['vid_count']} VIDs. "
        f"Rows written: {result['row_count']}. "
        f"Workbook: {result['output_path']}"
    )


if __name__ == "__main__":
    main()