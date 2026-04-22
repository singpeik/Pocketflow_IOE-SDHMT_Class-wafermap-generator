from pocketflow import Node
from utils.file_io import read_yaml_config, save_results
from utils.pyuber_client import execute_query
from utils.data_wrangling import wrangle_results
from utils.data_processing import analyze_data
from utils.reporting import generate_lot_level_rollup, generate_wafer_maps_and_ppt
from generate_reject_summary import generate_reject_ppt
import os
import pandas as pd

class FetchDataNode(Node):
    def prep(self, shared):
        # Get config path from params or default to 'config.yaml'
        config_path = self.params.get("config_path", "config.yaml")
        # Get filters
        filters = self.params.get("filters", {})
        
        if "filters" not in self.params:
             if self.params.get("filter_mode") == "lot":
                  filters = {
                       "lots": self.params.get("filter_data"), 
                       "product": "%8P%", 
                       "time": {"mode": "days", "days": 600}
                  }
        
        return config_path, filters

    def exec(self, prep_res):
        config_path, filters = prep_res
        print(f"Loading configuration from {config_path}...")
        config = read_yaml_config(config_path)

        if "data_source" not in config:
             raise ValueError("Missing required config key: data_source")
        
        if "output_path" not in config:
            config["output_path"] = "SDHMT die level data.csv"
        if "output_format" not in config:
            config["output_format"] = "csv"
            
        query = ""
        if "sql_file" in config:
            sql_file_path = config["sql_file"]
            if not os.path.exists(sql_file_path):
                 raise FileNotFoundError(f"SQL file specified in config not found: {sql_file_path}")
            with open(sql_file_path, "r") as f:
                query = f.read()
            print(f"Loaded SQL query from file: {sql_file_path}")
        elif "sql_query" in config:
            query = config["sql_query"]
        else:
             raise ValueError("Config must contain either 'sql_query' or 'sql_file'.")
        
        lot_condition = "1=1"
        lots = filters.get("lots", ["W%"])
        if isinstance(lots, str): lots = [lots]
        
        processed_lots = []
        for lot in lots:
            lot = lot.strip()
            if not lot: continue
            if '%' in lot:
                processed_lots.append(f"v0.lot LIKE '{lot}'")
            elif len(lot) in [7, 8]:
                processed_lots.append(f"v0.lot LIKE '{lot}%'")
            else:
                processed_lots.append(f"v0.lot LIKE '{lot}'")
        
        if processed_lots:
            lot_condition = "(" + " OR ".join(processed_lots) + ")"
        
        prod_condition = "1=1"
        prods = filters.get("products") 
        if not prods:
             single_prod = filters.get("product", "%8P%")
             if single_prod:
                 prods = [single_prod]
             else:
                 prods = ["%8P%"] 

        processed_prods = []
        for prod in prods:
            prod = prod.strip()
            if not prod: continue
            if '%' in prod:
                processed_prods.append(f"v0.devrevstep LIKE '{prod}'")
            else:
                processed_prods.append(f"v0.devrevstep = '{prod}'")
        
        if processed_prods:
            prod_condition = "(" + " OR ".join(processed_prods) + ")"

        time_condition = "1=1"
        time_cfg = filters.get("time", {})
        t_mode = time_cfg.get("mode", "days")
        
        clauses = []
        if lot_condition and lot_condition != "1=1": clauses.append(lot_condition)
        if prod_condition and prod_condition != "1=1": clauses.append(prod_condition)
        
        if t_mode == "days":
             days = time_cfg.get("days", 600)
             clauses.append(f"v0.test_end_date_time >= TRUNC(SYSDATE) - {days}")
        elif t_mode == "range":
             start = time_cfg.get("start")
             end = time_cfg.get("end")
             if start and end:
                 clauses.append(f"v0.test_end_date_time BETWEEN TO_DATE('{start}', 'MM-DD-YYYY') AND TO_DATE('{end}', 'MM-DD-YYYY') + 1")
        
        if not clauses:
             full_condition = "1=1"
        else:
             full_condition = " AND ".join(clauses)
             
        if "{FILTER_CONDITION}" in query:
            query = query.replace("{FILTER_CONDITION}", full_condition)
            print("Injected Combined Filters")
        elif "{LOT_ID}" in query:
             print("Warning: Using legacy {LOT_ID} replacement.")
             pass
             
        print(f"DEBUG: Full Query to execute:\n{query[:100]}...")
        
        datasource = config["data_source"]
        
        all_results = []
        if isinstance(datasource, list):
            for ds in datasource:
                print(f"Querying datasource: {ds}")
                results = execute_query(query, ds)
                all_results.extend(results)
        else:
            print(f"Querying datasource: {datasource}")
            all_results = execute_query(query, datasource)
            
        df = wrangle_results(all_results)
        
        return df, config, filters

    def post(self, shared, prep_res, exec_res):
        df, config, filters = exec_res
        shared["df"] = df
        shared["config"] = config
        shared["filters"] = filters
        return "default"

class SaveOutputNode(Node):
    def prep(self, shared):
        config = shared.get("config")
        df = shared.get("df")
        return df, config["output_path"], config["output_format"]

    def exec(self, inputs):
        df, output_path, output_format = inputs
        save_results(df, output_path, output_format)
        return output_path

    def post(self, shared, prep_res, exec_res):
        print(f"Flow completed. Output saved to {exec_res}")
        return "default"

class WaferMapCheckNode(Node):
    def prep(self, shared):
        return shared.get("df")

    def exec(self, df):
        if df is None or df.empty: return True
        
        map_json_path = "domain-knowledge/wafer-map/all_product_maps.json"
        try:
            import json
            import tkinter as tk
            from tkinter import filedialog, messagebox

            with open(map_json_path, 'r', encoding='utf-8') as f:
                maps = json.load(f)
            
            if 'DEVREVSTEP' not in df.columns:
                 return True
            
            bom_codes = df['DEVREVSTEP'].dropna().unique()
            
            updated = False
            for bom in bom_codes:
                bom_str = str(bom)
                # Ignore empty strings or missing mappings
                if bom_str.strip() and bom_str not in maps:
                    root = tk.Tk()
                    root.withdraw()
                    root.attributes('-topmost', True)
                    
                    msg = (f"No wafer map found in library for product BOM: {bom_str}.\n\n"
                           "Please upload the example-map file for this specific BOM code product.\n"
                           "Instructions to download:\n"
                           "1. Go to CATTS\n"
                           "2. Extended report\n"
                           "3. Die index reports\n"
                           "4. input lot8 to download example-map excel sheet.")
                    messagebox.showinfo("Missing Wafer Map", msg, parent=root)
                    
                    file_path = filedialog.askopenfilename(
                        parent=root,
                        title=f"Select example-map excel file for {bom_str}",
                        filetypes=[("Excel files", "*.xlsx *.xls")]
                    )
                    
                    if file_path:
                        try:
                            ex_df = pd.read_excel(file_path)
                            if 'X_LOCATION' in ex_df.columns and 'Y_LOCATION' in ex_df.columns:
                                coords = ex_df[['X_LOCATION', 'Y_LOCATION']].dropna().drop_duplicates()
                                active_dies = coords.astype(int).values.tolist()
                                
                                maps[bom_str] = {"active_dies": active_dies}
                                updated = True
                                messagebox.showinfo("Success", f"Map for {bom_str} added successfully with {len(active_dies)} dies!", parent=root)
                            else:
                                messagebox.showerror("Error", f"Uploaded file lacks X_LOCATION or Y_LOCATION.", parent=root)
                        except Exception as e:
                            messagebox.showerror("Error", f"Failed to read/process excel file:\n{e}", parent=root)
                    else:
                        messagebox.showwarning("Warning", "No file selected. Map generation for this product might result in empty backgrounds.", parent=root)
                    
                    root.destroy()
            
            if updated:
                 with open(map_json_path, 'w', encoding='utf-8') as f:
                      json.dump(maps, f, indent=4)
                      
        except Exception as e:
            print(f"Error checking wafer maps: {e}")
        
        return True

    def post(self, shared, prep_res, exec_res):
        return "default"

class DataProcessingNode(Node):
    def prep(self, shared):
        return shared.get("df")

    def exec(self, df):
        if df is None or df.empty:
            print("No data to process for pivot table.")
            return None

        print("DataProcessingNode: Starting analysis...")
        try:
            result = analyze_data(df)

            if result is not None:
                output_file = "wafer level rollup.xlsx"

                with pd.ExcelWriter(output_file, engine='openpyxl') as writer:
                    if isinstance(result, dict):
                        for sheet_name, sheet_df in result.items():        
                             sheet_df.to_excel(writer, sheet_name=sheet_name, index=False)
                    else:
                        result.to_excel(writer, sheet_name="Analysis", index=False)

                print(f"Analysis results saved to {output_file}")
                return result
            else:
                 print("Analysis returned no results.")
                 return None

        except Exception as e:
            print(f"Error during data processing: {e}")
            import traceback
            traceback.print_exc()
            return None

    def post(self, shared, prep_res, exec_res):
        if exec_res is not None:
             shared["pivot_df"] = exec_res
        return "default"

class LotLevelRollupNode(Node):
    def prep(self, shared):
        return shared.get("pivot_df")
    
    def exec(self, pivot_df):
        if pivot_df is None:
            print("No pivot_df found to run lot level rollup.")
            return None
        generate_lot_level_rollup("wafer level rollup.xlsx", "lot level rollup.xlsx")
        return "lot level rollup.xlsx"
    
    def post(self, shared, prep_res, exec_res):
        if exec_res:
            print(f"Lot level rollup completed. Output saved to {exec_res}")
        return "default"

class ReportGenerationNode(Node):
    def prep(self, shared):
        return shared.get("filters", {})
    
    def exec(self, filters):
        die_csv = "SDHMT die level data.csv"
        wafer_xlsx = "wafer level rollup.xlsx"
        lot_xlsx = "lot level rollup.xlsx"
        map_json = "domain-knowledge/wafer-map/all_product_maps.json"
        
        from utils.reporting import generate_wafer_maps_and_ppt
        generate_wafer_maps_and_ppt(die_csv, lot_xlsx, wafer_xlsx, map_json, "SDHMT_Report.pptx", filters=filters)
        
        return "SDHMT_Report.pptx"
    
    def post(self, shared, prep_res, exec_res):
        print(f"Report Generation completed. Output saved to {exec_res}")
        return "default"

class GenerateRejectSummaryNode(Node):
    def prep(self, shared):
        return None
    
    def exec(self, _):
        die_csv = "SDHMT die level data.csv"
        map_json = "domain-knowledge/wafer-map/all_product_maps.json"
        from generate_reject_summary import generate_reject_ppt
        generate_reject_ppt(die_csv, map_json, "SDHMT reject bin summary.pptx")
        return "SDHMT reject bin summary.pptx"
    
    def post(self, shared, prep_res, exec_res):
        print(f"Reject Binary Summary generated. Output saved to {exec_res}")
        return "default"
