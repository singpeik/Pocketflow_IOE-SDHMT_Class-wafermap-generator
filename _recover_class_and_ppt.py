"""
One-shot recovery: apply cached AQUA Class data into the current Final workbook
and regenerate the MRB summary PPT.
"""
from utils.ioe_workflow import apply_aqua_class_bins_to_final_workbook, AQUA_CLASS_SHEET
from utils.reporting import generate_ioe_mrb_summary_ppt

FINAL_WORKBOOK = r"outputs\Final_20260604.xlsx"
AQUA_CACHE = r"outputs\AQUA class_7820_20260604_recovery.xlsx"
IOE_MAP = r"domain-knowledge\wafer-map\ioe_wafer_map.json"
OUTPUT_PPT = r"outputs\IOE MRB map summary20260604_combined.pptx"

print("Applying cached AQUA Class bins to", FINAL_WORKBOOK, "...")
_, wb_summary = apply_aqua_class_bins_to_final_workbook(
    final_workbook_path=FINAL_WORKBOOK,
    aqua_workbook_path=AQUA_CACHE,
    aqua_sheet_name=AQUA_CLASS_SHEET,
)
print(
    f"  Matched {wb_summary['matched_visual_ids']} CATTS Visual_IDs to Class bins. "
    f"Sheet written: {wb_summary['aqua_sheet']}."
)

print("Regenerating MRB summary PPT ...")
report = generate_ioe_mrb_summary_ppt(
    final_workbook_path=FINAL_WORKBOOK,
    ioe_map_path=IOE_MAP,
    output_ppt_path=OUTPUT_PPT,
    output_dir="outputs",
)
print("Done.", report["output_ppt"])
