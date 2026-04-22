SELECT /*+  use_nl (dt) use_nl (di) */
          v0.lot AS lot
         ,v0.operation AS operation
         ,v0.devrevstep AS devrevstep
         ,To_Char(v0.test_end_date_time,'yyyy-mm-dd hh24:mi:ss') AS test_end_date
         ,v0.latest_flag AS session_latest_flag
         ,dt.latest_flag AS device_latest_flag
         ,v0.program_name AS program_name
         ,v0.wafer_id AS wafer_id
         ,di.sort_lot AS sort_lot
         ,v0.wafer_scribe AS wafer_scribe
         ,di.sort_wafer_id AS sort_wafer_id
         ,dt.sort_x AS sort_x
         ,dt.sort_y AS sort_y
         ,dt.interface_bin AS interface_bin
         ,dt.functional_bin AS functional_bin
FROM 
A_Testing_Session v0
INNER JOIN A_Device_Testing dt ON v0.lao_start_ww + 0 = dt.lao_start_ww AND v0.ts_id + 0 = dt.ts_id
LEFT JOIN A_Device_Item di ON dt.di_id = di.di_id
WHERE 1=1
 AND      v0.valid_flag = 'Y' 
 AND      dt.within_lao_latest_flag = 'Y' 
 AND      {FILTER_CONDITION}
 AND      v0.operation In ('197254'
,'119327')