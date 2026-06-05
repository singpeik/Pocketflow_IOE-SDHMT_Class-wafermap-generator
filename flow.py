from pocketflow import Flow
from nodes import FetchDataNode, SaveOutputNode, WaferMapCheckNode, DataProcessingNode, LotLevelRollupNode, ReportGenerationNode, GenerateRejectSummaryNode
from nodes import GenerateIOEWaferMapNode, CollectIOEInputsNode, FilterCATTSRawReportNode, FetchSDHMTDataNode, GenerateIOEMRBReportNode

def create_pyuber_flow():
    """Create and return the PyUber SQL execution flow."""
    # Create nodes
    fetch_data = FetchDataNode()
    save_results = SaveOutputNode()
    wafer_map_check = WaferMapCheckNode()
    process_data = DataProcessingNode()
    lot_rollup = LotLevelRollupNode()
    report_gen = ReportGenerationNode()
    reject_summary = GenerateRejectSummaryNode()

    # Connect nodes in sequence
    fetch_data >> save_results >> wafer_map_check >> process_data >> lot_rollup >> report_gen >> reject_summary
    # Create flow starting with fetch_data
    return Flow(start=fetch_data)


def create_ioe_flow(stop_after_step=None):
    """Create and return the IOE intake workflow."""
    generate_ioe_map = GenerateIOEWaferMapNode()
    collect_inputs = CollectIOEInputsNode()
    filter_raw_report = FilterCATTSRawReportNode()
    fetch_sdhmt = FetchSDHMTDataNode()
    generate_mrb_report = GenerateIOEMRBReportNode()

    generate_ioe_map >> collect_inputs >> filter_raw_report >> fetch_sdhmt

    if stop_after_step == 4:
        return Flow(start=generate_ioe_map)

    # Step 5 is intentionally standalone via fetch_aqua_class_data.py.
    # Step 6 can run only after standalone Step 5 writes Class IB/FB data into Final workbook.
    fetch_sdhmt >> generate_mrb_report
    return Flow(start=generate_ioe_map)
