import pandas as pd
import json
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.dml.color import RGBColor
import traceback

COLORS = ['yellow', 'orange', 'plum', 'cyan', 'pink', 'lightblue', 'gold', 'salmon', 'tan', 'khaki', 'coral', 'lightgrey', 'thistle']

def generate_lot_level_rollup(wafer_path, lot_path):
    print(f'Reading {wafer_path} for lot_level_rollup...')
    ib_pivot = pd.read_excel(wafer_path, sheet_name='IB pivot')
    fb_pivot = pd.read_excel(wafer_path, sheet_name='FB pivot')
    
    # We want to keep DEVREVSTEP, so group by LOT and DEVREVSTEP
    ib_lot = ib_pivot.groupby(['LOT', 'DEVREVSTEP']).sum(numeric_only=True).reset_index()
    if 'WAFER_SCRIBE' in ib_lot.columns:
        ib_lot.drop(columns=['WAFER_SCRIBE'], inplace=True)
        
    fb_lot = fb_pivot.groupby(['LOT', 'DEVREVSTEP']).sum(numeric_only=True).reset_index()
    if 'WAFER_SCRIBE' in fb_lot.columns:
        fb_lot.drop(columns=['WAFER_SCRIBE'], inplace=True)
        
    combined_lot = pd.merge(ib_lot, fb_lot, on=['LOT', 'DEVREVSTEP'], how='outer').fillna(0)
    
    with pd.ExcelWriter(lot_path, engine='openpyxl') as writer:
        ib_lot.to_excel(writer, sheet_name='IB lot rollup', index=False)
        fb_lot.to_excel(writer, sheet_name='FB lot rollup', index=False)
        combined_lot.to_excel(writer, sheet_name='IB+FB lot rollup', index=False)

    print(f'Saved lot level rollup to {lot_path}')
    return combined_lot

def get_base_bin(val, is_fb):
    if pd.isnull(val): return None
    v_str = str(int(val))
    if is_fb:
        return v_str[:-2] if len(v_str) > 2 else v_str
    return v_str

def draw_wafer_map(fig_name, active_dies, die_data, title, val_col, color_map, is_fb=False, fb_data=None):
    fig, ax = plt.subplots(figsize=(6, 6))
    xs, ys = [], []
    for x, y in active_dies:
        xs.append(x)
        ys.append(y)
        
    ax.scatter(xs, ys, color='gainsboro', marker='s', s=400, edgecolor='white')
    
    for x, y in active_dies:
        val = die_data.get((x, y))
        if val is not None and pd.notnull(val):
            b = get_base_bin(val, is_fb)
            
            fb_val = fb_data.get((x, y)) if fb_data else die_data.get((x, y))
            is_blue_93 = False
            if fb_val is not None and pd.notnull(fb_val):
                fb_str = str(int(fb_val))
                if fb_str.startswith('93') and fb_str != '9301':
                    is_blue_93 = True

            if b == '1':
                c = '#98FB98' # Pale Green
            elif b == '6' or (is_fb and str(b).startswith('6')):
                c = '#FFFFE0' # Light Yellow / Tint Yellow
            elif is_blue_93 and (is_fb or b == '93'):
                c = '#ADD8E6' # Light Blue
            elif b == '93':
                c = '#E0E0E0' # Lighter Grey
            else:
                if b not in color_map:
                    color_map[b] = COLORS[len(color_map) % len(COLORS)]
                c = color_map[b]
                
            # Make functional bin names smaller so they don't overlap as badly
            fsize = 7 if is_fb else 11
            ax.text(x, y, str(int(val)), ha='center', va='center', fontsize=fsize, color='black', zorder=3, weight='bold')
            ax.scatter([x], [y], color=c, marker='s', s=550, edgecolor='white', zorder=2, alpha=0.65)
            
    ax.set_aspect('equal')
    ax.set_title(title, fontsize=12)
    ax.spines['top'].set_visible(False)
    ax.spines['right'].set_visible(False)
    ax.spines['bottom'].set_color('#888888')
    ax.spines['left'].set_color('#888888')
    ax.tick_params(axis='both', colors='#888888', labelsize=8)
    ax.xaxis.set_major_locator(MultipleLocator(1))
    ax.yaxis.set_major_locator(MultipleLocator(1))
    ax.set_xlabel('X Coordinate', fontsize=9, color='#555555', weight='bold')
    ax.set_ylabel('Y Coordinate', fontsize=9, color='#555555', weight='bold')
    plt.tight_layout()
    plt.savefig(fig_name, dpi=120)
    plt.close()

def _add_df_to_slide(slide, df, title=None, left=Inches(0.5), top=Inches(1.5), width=Inches(9.0), height=Inches(5.0), font_size=Pt(10), title_size=Pt(20), link_col=None, highlight_bincounts=False):
    if title:
        # Instead of clobbering slide.shapes.title, we add a separate textbox
        # right above the table so that the main slide title remains intact.
        txBox = slide.shapes.add_textbox(left, top - Inches(0.4), width, Inches(0.4))
        p = txBox.text_frame.paragraphs[0]
        p.text = title
        p.font.size = title_size
        p.font.bold = True
        
    rows, cols = df.shape
    if rows == 0 or cols == 0: return {}
    lot_links = {}
    try:
        table_shape = slide.shapes.add_table(rows+1, cols, left, top, width, height)
        table = table_shape.table
        
        for c, col_name in enumerate(df.columns):
            if col_name == 'LOT': table.columns[c].width = Inches(1.5)
            elif col_name == 'Wafer Count': table.columns[c].width = Inches(0.8)
            elif col_name == 'WAFER_SCRIBE': table.columns[c].width = Inches(1.5)

            cell = table.cell(0, c)
            cell.text = str(col_name)
            for p in cell.text_frame.paragraphs:
                p.font.size = font_size
                
        for r in range(rows):
            for c in range(cols):
                val = df.iloc[r, c]
                cell = table.cell(r+1, c)
                col_name = str(df.columns[c])
                
                if pd.notnull(val) and isinstance(val, (int, float)):
                    if int(val) == val: val_text = str(int(val))
                    else: val_text = str(val)
                else:
                    val_text = str(val) if pd.notnull(val) else ''
                    
                cell.text = ''
                p = cell.text_frame.paragraphs[0]
                run = p.add_run()
                run.text = val_text
                run.font.size = font_size
                
                if highlight_bincounts and val_text != '' and val_text != '0':
                    if col_name.startswith('IB') or col_name.startswith('FB'):
                        b = col_name[2:]
                        is_black = False
                        if col_name.startswith('IB'):
                            if b in ['1', '93', '6']: is_black = True
                        else:
                            if b == '1' or (len(b) == 3 and b.startswith('1')) or b == '9301' or str(b).startswith('6'): is_black = True
                        
                        if not is_black:
                            run.font.color.rgb = RGBColor(255, 0, 0)
                
                if link_col and col_name == link_col:
                    lot_links[val_text] = run

    except Exception as e:
        print(f'Error adding table to slide: {e}')
        
    return lot_links

def add_internal_link(run, slide_source, slide_target):
    run.hyperlink.address = 'dummy'
    ns = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    rId = slide_source.part.relate_to(slide_target.part, RT.SLIDE)
    run.hyperlink._hlinkClick.set(f'{{{ns}}}id', rId)
    run.hyperlink._hlinkClick.set('action', 'ppaction://hlinksldjump')

def generate_wafer_maps_and_ppt(die_csv, lot_xlsx, wafer_xlsx, map_json, output_ppt_path, filters=None):
    if filters is None:
        filters = {}
    print('Generating PPT Report...')
    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt
    except ImportError:
        print('python-pptx not installed.')
        return

    try:
        maps = json.load(open(map_json, encoding='utf-8'))
        fst8 = maps.get('8FST', {})
        active_dies = fst8.get('active_dies', [])
        
        die_df = pd.read_csv(die_csv)
        
        ib_wafer = pd.read_excel(wafer_xlsx, sheet_name='IB pivot')
        fb_wafer = pd.read_excel(wafer_xlsx, sheet_name='FB pivot')
        
        prs = Presentation()
        prs.slide_width = Inches(13.3333333)
        prs.slide_height = Inches(7.5)
        
        # Extract filters from passed-in dictionary
        import datetime
        try:
            products = filters.get('products', 'N/A')
            lots = filters.get('lots', 'N/A')
            time_cfg = filters.get('time', {})
            time_str = f"Mode: {time_cfg.get('mode', 'N/A')}, Days: {time_cfg.get('days', 'N/A')}"
        except:
            products, lots, time_str = 'N/A', 'N/A', 'N/A'
            
        today_str = datetime.date.today().strftime('%m/%d/%Y')
        
        slide = prs.slides.add_slide(prs.slide_layouts[0])
        slide.shapes.title.text = 'Pocketflow SDHMT wafer map generator'
        slide.placeholders[1].text = f'generated by pocketflow on {today_str}\npocketflow app author: Yang1.Xiang\n\nFilters Applied:\nProduct BOM: {products}\nLot: {lots}\nTime Range: {time_str}'
        for p in slide.placeholders[1].text_frame.paragraphs:
            p.font.size = Pt(14)
            
        slide_all = prs.slides.add_slide(prs.slide_layouts[6]) # Blank layout
        
        ib_lot_all = pd.read_excel(lot_xlsx, sheet_name='IB lot rollup')
        fb_lot_all = pd.read_excel(lot_xlsx, sheet_name='FB lot rollup')
        
        wafer_counts = ib_wafer.groupby('LOT')['WAFER_SCRIBE'].nunique().reset_index()
        wafer_counts.rename(columns={'WAFER_SCRIBE': 'Wafer Count'}, inplace=True)
        ib_lot_all = pd.merge(ib_lot_all, wafer_counts, on='LOT', how='left')
        
        # Ensure DEVREVSTEP is right after LOT if it exists
        cols = ['LOT']
        if 'DEVREVSTEP' in ib_lot_all.columns: cols.append('DEVREVSTEP')
        cols.append('Wafer Count')
        cols.extend([c for c in ib_lot_all.columns if c not in ['LOT', 'DEVREVSTEP', 'Wafer Count']])
        
        ib_lot_all = ib_lot_all[cols]
        
        for col in list(ib_lot_all.columns):
            if col not in ['LOT', 'DEVREVSTEP', 'Wafer Count']:
                if (ib_lot_all[col] == 0).all(): ib_lot_all.drop(columns=[col], inplace=True)
                
        # Do the same for FB lot all
        fb_lot_all = pd.merge(fb_lot_all, wafer_counts, on='LOT', how='left')
        fb_cols = ['LOT']
        if 'DEVREVSTEP' in fb_lot_all.columns: fb_cols.append('DEVREVSTEP')
        fb_cols.append('Wafer Count')
        fb_cols.extend([c for c in fb_lot_all.columns if c not in ['LOT', 'DEVREVSTEP', 'Wafer Count']])
        fb_lot_all = fb_lot_all[fb_cols]

        for col in list(fb_lot_all.columns):
            if col not in ['LOT', 'DEVREVSTEP', 'Wafer Count']:
                if (fb_lot_all[col] == 0).all(): fb_lot_all.drop(columns=[col], inplace=True)
                
        ib_links_run_map = _add_df_to_slide(slide_all, ib_lot_all, title='All Lots - IB & FB Summary', left=Inches(0.5), top=Inches(1.2), width=Inches(12.0), height=Inches(2.5), font_size=Pt(8), title_size=Pt(18), link_col='LOT', highlight_bincounts=True)
        fb_links_run_map = _add_df_to_slide(slide_all, fb_lot_all, title=None, left=Inches(0.5), top=Inches(4.5), width=Inches(12.0), height=Inches(2.5), font_size=Pt(8), link_col='LOT', highlight_bincounts=True)
        
        lots = die_df['LOT'].unique()
        lot_target_slides = {}

        for lot in lots:
            lot_ib_wafer = ib_wafer[ib_wafer['LOT'] == lot].copy()
            lot_fb_wafer = fb_wafer[fb_wafer['LOT'] == lot].copy()
            
            if 'LOT' in lot_ib_wafer.columns: lot_ib_wafer.drop(columns=['LOT'], inplace=True)
            if 'LOT' in lot_fb_wafer.columns: lot_fb_wafer.drop(columns=['LOT'], inplace=True)
            
            for col in list(lot_ib_wafer.columns):
                if col not in ['WAFER_SCRIBE', 'DEVREVSTEP']:
                    if (lot_ib_wafer[col] == 0).all(): lot_ib_wafer.drop(columns=[col], inplace=True)

            for col in list(lot_fb_wafer.columns):
                if col not in ['WAFER_SCRIBE', 'DEVREVSTEP']:
                    if (lot_fb_wafer[col] == 0).all(): lot_fb_wafer.drop(columns=[col], inplace=True)
            
            # Ensure WAFER_SCRIBE and DEVREVSTEP are at the front
            def reorder_lot_cols(df):
                cols = []
                if 'WAFER_SCRIBE' in df.columns: cols.append('WAFER_SCRIBE')
                if 'DEVREVSTEP' in df.columns: cols.append('DEVREVSTEP')
                cols.extend([c for c in df.columns if c not in ['WAFER_SCRIBE', 'DEVREVSTEP']])
                return df[cols]
                
            lot_ib_wafer = reorder_lot_cols(lot_ib_wafer)
            lot_fb_wafer = reorder_lot_cols(lot_fb_wafer)
            
            devrevstep_lot_val = 'Unknown'
            if 'DEVREVSTEP' in lot_ib_wafer.columns and not lot_ib_wafer.empty:
                devrevstep_lot_val = str(lot_ib_wafer['DEVREVSTEP'].iloc[0])
            
            slide_lot_summary = prs.slides.add_slide(prs.slide_layouts[5])
            lot_target_slides[lot] = slide_lot_summary
            
            try:
                title_shape = slide_lot_summary.shapes.title
                title_shape.text = f'Lot {lot} ({devrevstep_lot_val}) IB and FB summary'
                if title_shape.text_frame.paragraphs:
                    for p in title_shape.text_frame.paragraphs:
                        p.font.size = Pt(18)
            except Exception: pass
            
            _add_df_to_slide(slide_lot_summary, lot_ib_wafer, title='IB Summary', left=Inches(0.5), top=Inches(1.5), width=Inches(12.0), height=Inches(2.0), font_size=Pt(9), highlight_bincounts=True)
            _add_df_to_slide(slide_lot_summary, lot_fb_wafer, title='FB Summary', left=Inches(0.5), top=Inches(4.2), width=Inches(12.0), height=Inches(2.0), font_size=Pt(9), highlight_bincounts=True)

            wafers = die_df[die_df['LOT'] == lot]['WAFER_SCRIBE'].unique()
            for w_idx, wafer in enumerate(wafers):
                color_map = {}
                
                ib_stats = ib_wafer[(ib_wafer['LOT'] == lot) & (ib_wafer['WAFER_SCRIBE'] == wafer)].copy()
                fb_stats = fb_wafer[(fb_wafer['LOT'] == lot) & (fb_wafer['WAFER_SCRIBE'] == wafer)].copy()
                
                if 'LOT' in ib_stats.columns: ib_stats.drop(columns=['LOT'], inplace=True)
                if 'WAFER_SCRIBE' in ib_stats.columns: ib_stats.drop(columns=['WAFER_SCRIBE'], inplace=True)
                
                if 'LOT' in fb_stats.columns: fb_stats.drop(columns=['LOT'], inplace=True)
                if 'WAFER_SCRIBE' in fb_stats.columns: fb_stats.drop(columns=['WAFER_SCRIBE'], inplace=True)
                
                # We don't want DEVREVSTEP in the stats table underneath the map either
                if 'DEVREVSTEP' in ib_stats.columns: ib_stats.drop(columns=['DEVREVSTEP'], inplace=True)
                if 'DEVREVSTEP' in fb_stats.columns: fb_stats.drop(columns=['DEVREVSTEP'], inplace=True)
                
                for col in list(ib_stats.columns):
                    if (ib_stats[col] == 0).all(): ib_stats.drop(columns=[col], inplace=True)

                for col in list(fb_stats.columns):
                    if (fb_stats[col] == 0).all(): fb_stats.drop(columns=[col], inplace=True)
                
                w_df = die_df[(die_df['LOT'] == lot) & (die_df['WAFER_SCRIBE'] == wafer)]
                
                devrevstep_val = 'Unknown'
                if 'DEVREVSTEP' in w_df.columns and not w_df.empty:
                    devrevstep_val = str(w_df['DEVREVSTEP'].iloc[0])
                
                # Fetch specific active dies for this wafer's DEVREVSTEP (defaults to 8FST if not found)
                wafer_active_dies = maps.get(devrevstep_val, maps.get('8FST', {})).get('active_dies', active_dies)
                
                ib_map_dict = {}
                fb_map_dict = {}
                for _, row in w_df.iterrows():
                    x, y = row.get('SORT_X'), row.get('SORT_Y')
                    ib = row.get('INTERFACE_BIN')
                    fb = row.get('FUNCTIONAL_BIN')
                    if pd.notnull(x) and pd.notnull(y):
                        ib_map_dict[(int(x), int(y))] = ib
                        fb_map_dict[(int(x), int(y))] = fb
                        
                ib_fig = f'ib_map_{lot}_{wafer}.png'
                fb_fig = f'fb_map_{lot}_{wafer}.png'
                
                draw_wafer_map(ib_fig, wafer_active_dies, ib_map_dict, f'IB Map - Wafer {wafer} ({devrevstep_val})', 'IB', color_map, is_fb=False, fb_data=fb_map_dict)
                draw_wafer_map(fb_fig, wafer_active_dies, fb_map_dict, f'FB Map - Wafer {wafer} ({devrevstep_val})', 'FB', color_map, is_fb=True, fb_data=fb_map_dict)
                
                slide_maps = prs.slides.add_slide(prs.slide_layouts[5])
                
                try:
                    title_shape = slide_maps.shapes.title
                    title_shape.text = f'Lot {lot}, Wafer {wafer} | {devrevstep_val} Maps & Details'
                    if title_shape.text_frame.paragraphs:
                        for p in title_shape.text_frame.paragraphs:
                            p.font.size = Pt(18)
                except Exception: pass
                
                slide_maps.shapes.add_picture(ib_fig, Inches(0.5), Inches(1.3), width=Inches(5.0))
                slide_maps.shapes.add_picture(fb_fig, Inches(6.5), Inches(1.3), width=Inches(5.0))
                
                _add_df_to_slide(slide_maps, ib_stats, title=None, left=Inches(0.5), top=Inches(6.4), width=Inches(5.0), height=Inches(0.8), font_size=Pt(8), highlight_bincounts=True)
                _add_df_to_slide(slide_maps, fb_stats, title=None, left=Inches(6.5), top=Inches(6.4), width=Inches(5.0), height=Inches(0.8), font_size=Pt(8), highlight_bincounts=True)
                
                os.remove(ib_fig)
                os.remove(fb_fig)
                
        for lot, run in ib_links_run_map.items():
            target_slide = lot_target_slides.get(lot)
            if target_slide and run:
                try:
                    add_internal_link(run, slide_all, target_slide)
                    run.font.color.rgb = RGBColor(0, 0, 255)
                    run.font.underline = True
                except Exception as ex:
                    pass

        prs.save(output_ppt_path)
        print(f'Saved PPT to {output_ppt_path}')
        
    except Exception as e:
        print(f'Error drawing maps/PPT: {e}')
        traceback.print_exc()

