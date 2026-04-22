from pocketflow import Flow
from nodes import FetchDataNode, SaveOutputNode, WaferMapCheckNode, DataProcessingNode, LotLevelRollupNode, ReportGenerationNode, GenerateRejectSummaryNode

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
