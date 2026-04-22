from flow import create_pyuber_flow
import argparse
import tkinter as tk
from tkinter import simpledialog, ttk
from datetime import datetime, timedelta

def get_user_input():
    """Popup window to ask for filters (Lot, Product, Time)."""
    user_data = {}
    
    try:
        from tkinter import scrolledtext
        
        root = tk.Tk()
        root.title("PyUber Data Filter")
        
        # Use simple geometry to ensure visibility on most screens
        root.geometry("500x650+100+100")
        
        # Force window to front
        root.lift()
        root.attributes('-topmost', True)
        root.focus_force()
        root.after(1000, lambda: root.attributes('-topmost', False))
        
        # === 1. Lot ID Section ===
        lf_lot = tk.LabelFrame(root, text="1. Lot IDs (Default: W%)", padx=10, pady=5)
        lf_lot.pack(fill="x", padx=10, pady=5)
        
        tk.Label(lf_lot, text="Enter Lot IDs (one per line):").pack(anchor="w")
        txt_lot = scrolledtext.ScrolledText(lf_lot, wrap=tk.WORD, height=6)
        txt_lot.pack(fill="both", expand=True)
        txt_lot.insert("1.0", "W%") # Default
        
        # === 2. Product Section ===
        lf_prod = tk.LabelFrame(root, text="2. Product / DevRevStep (Default: %8P%)", padx=10, pady=5)
        lf_prod.pack(fill="x", padx=10, pady=5)
        
        tk.Label(lf_prod, text="Enter Products (one per line):").pack(anchor="w")
        txt_prod = scrolledtext.ScrolledText(lf_prod, wrap=tk.WORD, height=4)
        txt_prod.pack(fill="both", expand=True)
        txt_prod.insert("1.0", "%8P%") # Default
        
        # === 3. Time Section ===
        lf_time = tk.LabelFrame(root, text="3. Time Window", padx=10, pady=5)
        lf_time.pack(fill="x", padx=10, pady=5)
        
        time_mode_var = tk.StringVar(value="days")
        
        # Option A: Last N Days
        frame_days = tk.Frame(lf_time)
        rb_days = tk.Radiobutton(frame_days, text="Last N Days", variable=time_mode_var, value="days")
        rb_days.pack(side="left")
        entry_days = tk.Entry(frame_days, width=10)
        entry_days.pack(side="left", padx=5)
        entry_days.insert(0, "600") # Default
        frame_days.pack(anchor="w", fill="x")
        
        # Option B: Specific Range
        frame_range = tk.Frame(lf_time)
        rb_range = tk.Radiobutton(frame_range, text="Specific Range (MM-DD-YYYY)", variable=time_mode_var, value="range")
        rb_range.pack(anchor="w")
        
        frame_dates = tk.Frame(frame_range, padx=20)
        tk.Label(frame_dates, text="Start:").pack(side="left")
        entry_start = tk.Entry(frame_dates, width=15)
        entry_start.pack(side="left", padx=5)
        
        tk.Label(frame_dates, text="End:").pack(side="left")
        entry_end = tk.Entry(frame_dates, width=15)
        entry_end.pack(side="left", padx=5)
        frame_dates.pack(anchor="w")
        
        frame_range.pack(anchor="w", fill="x", pady=5)
        
        # Set default dates for range option (just in case they switch)
        dt_now = datetime.now()
        dt_past = dt_now - timedelta(days=7)
        entry_start.insert(0, dt_past.strftime("%m-%d-%Y"))
        entry_end.insert(0, dt_now.strftime("%m-%d-%Y"))

        def on_submit():
            # Harvest Lots
            raw_lots = txt_lot.get("1.0", tk.END).strip()
            if not raw_lots:
                lots = ["W%"]
            else:
                lots = [line.strip() for line in raw_lots.splitlines() if line.strip()]
                if not lots: lots = ["W%"]
            
            # Harvest Product
            raw_prods = txt_prod.get("1.0", tk.END).strip()
            if not raw_prods:
                prods = ["%8P%"] # Default
            else:
                prods = [line.strip() for line in raw_prods.splitlines() if line.strip()]
                if not prods: prods = ["%8P%"]

            # Harvest Time
            t_mode = time_mode_var.get()
            time_data = {"mode": t_mode}
            
            if t_mode == "days":
                try:
                    time_data["days"] = int(entry_days.get().strip())
                except ValueError:
                    time_data["days"] = 600
            else:
                time_data["start"] = entry_start.get().strip()
                time_data["end"] = entry_end.get().strip()
            
            user_data["filters"] = {
                "lots": lots,
                "products": prods,
                "time": time_data
            }
            root.destroy()

        submit_btn = tk.Button(root, text="Run Analysis", command=on_submit, height=2, width=15, bg='#e1e1e1')
        submit_btn.pack(pady=15)
        
        root.mainloop()
        return user_data

    except ImportError:
        print("Tkinter not available. Using defaults.")
        return {
            "filters": {
                "lots": ["W%"],
                "products": ["%8P%"],
                "time": {"mode": "days", "days": 600}
            }
        }
    except Exception as e:
        print(f"Error showing popup: {e}. Using defaults.")
        return {
            "filters": {
                "lots": ["W%"],
                "products": ["%8P%"],
                "time": {"mode": "days", "days": 600}
            }
        }

def main():
    parser = argparse.ArgumentParser(description="PyUber SQL Runner")
    parser.add_argument("--config", default="config.yaml", help="Path to the YAML configuration file")
    args = parser.parse_args()

    shared = {
        "config": None,
        "df": None,
        "pivot_df": None
    }

    print(f"Starting PyUber Flow with config: {args.config}")
    
    # Ask for User Input
    print("Prompting for Input...")
    user_results = get_user_input()
    
    if not user_results or "filters" not in user_results:
        print("No input provided. Exiting.")
        return

    filters = user_results["filters"]
    print(f"Filters applied: {filters}")
    
    flow = create_pyuber_flow()
    
    # Pass config path and filters
    params = {
        "config_path": args.config,
        "filters": filters
    }
    
    flow.set_params(params)
    flow.run(shared)
    
    if shared.get("df") is not None and not shared["df"].empty:
        print("Flow finished successfully.")
        return shared["df"]
    else:
        print("Flow finished but no results found (or failed).")
        return None

if __name__ == "__main__":
    main()
