import csv
import gzip
import json
import random
import time
from datetime import datetime
from pathlib import Path

import requests
from requests_kerberos import HTTPKerberosAuth, OPTIONAL


DEFAULT_MIDAS_BASE_URL = "https://chm1px.intel.com/MidasHbaseWebApi"
DEFAULT_MIDAS_ENDPOINT = "/api/v1/reports/commonreports/genericreport_async"
DEFAULT_CLASS_SQL_TEMPLATE = Path("Class.sql")
DEFAULT_CLASS_OUTPUT_DIR = Path("outputs/class_fetch")
DEFAULT_CERT_PATH = Path("utils/IntelChain.pem")


class MidasExecutionError(RuntimeError):
    pass


def _request_with_ssl_fallback(method, url, *, headers, auth, cert_path, timeout, **kwargs):
    verify = str(cert_path)
    try:
        return requests.request(
            method,
            url,
            headers=headers,
            auth=auth,
            verify=verify,
            timeout=timeout,
            **kwargs,
        )
    except requests.exceptions.SSLError:
        return requests.request(
            method,
            url,
            headers=headers,
            auth=auth,
            verify=False,
            timeout=timeout,
            **kwargs,
        )


def os_getlogin():
    try:
        import os

        return os.getlogin()
    except OSError:
        import getpass

        return getpass.getuser()


def _load_true_vids(vid_csv_path, limit=None):
    vid_path = Path(vid_csv_path)
    if not vid_path.exists():
        raise FileNotFoundError(f"VID.csv not found: {vid_path}")

    vids = []
    with vid_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if "VISUAL_ID" not in (reader.fieldnames or []):
            raise ValueError("VID.csv must contain a VISUAL_ID column.")

        for row in reader:
            value = str(row.get("VISUAL_ID") or "").strip()
            if not value or "_" in value:
                continue
            vids.append(value)

    deduped = list(dict.fromkeys(vids))
    if limit is not None:
        deduped = deduped[: int(limit)]
    if not deduped:
        raise ValueError("VID.csv does not contain any true VID values.")
    return deduped


def _parse_query_template(query_template_path):
    query_path = Path(query_template_path)
    if not query_path.exists():
        raise FileNotFoundError(f"MIDAS query template not found: {query_path}")

    lines = query_path.read_text(encoding="utf-8").splitlines(keepends=True)
    sections = {
        "inpqry": "",
        "msqry": "",
        "dsqry": "",
        "tname": "",
        "dsqry_flexcol_header": "",
        "tname_value_filter": "",
    }

    current_section = None
    for line in lines:
        upper_line = line.upper()

        if "INSERT" in upper_line and "GTT_" in upper_line:
            current_section = None
            if "GTT_INPUT" in upper_line:
                current_section = "inpqry"
            elif "GTT_UNIT" in upper_line:
                current_section = "msqry"
            elif "GTT_DATA" in upper_line:
                current_section = "dsqry"
            elif "GTT_TESTNAME" in upper_line:
                current_section = "tname"

        if "FLEXCOL_HEADER" in upper_line:
            current_section = "dsqry_flexcol_header"
            cleaned = upper_line.replace("FLEXCOL_HEADER", "").replace(":", "").strip()
            sections[current_section] += cleaned
            continue

        if "TNAME_VALUE_FILTER" in upper_line:
            current_section = "tname_value_filter"
            cleaned = upper_line.replace("TNAME_VALUE_FILTER", "").replace(":", "").strip()
            sections[current_section] += cleaned
            continue

        if current_section:
            sections[current_section] += line

    sections["dsqry_flexcol_header"] = sections["dsqry_flexcol_header"].replace("\n", "").replace("\r", "")
    sections["tname_value_filter"] = sections["tname_value_filter"].replace("\n", "").replace("\r", "")
    return sections


def _build_payload(query_template_path, vid_csv_path, vid_limit=None, caller_app="IOEClassFetch"):
    query_sections = _parse_query_template(query_template_path)
    true_vids = _load_true_vids(vid_csv_path, limit=vid_limit)
    ticket = (
        f"{caller_app}_{os_getlogin()}_"
        f"{datetime.now().strftime('%y%m%d%H%M%S')}_{random.randrange(100000, 900000)}"
    )

    payload = {
        "ctx": {"caller_app": caller_app},
        "ticket": ticket,
        "inpqry": query_sections["inpqry"],
        "inp_vid_list": ",".join(true_vids),
        "msqry": query_sections["msqry"],
        "dsqry": query_sections["dsqry"],
        "dsqry_flexcol_header": query_sections["dsqry_flexcol_header"],
        "tname": query_sections["tname"],
        "tname_value_filter": query_sections["tname_value_filter"],
        "pf_output_columns": "",
        "output_format": "PIVOT",
        "pivot_ssid": "YES",
        "show_all_test_results": "YES",
        "fuse_id_display": "NO",
        "output_file_format": "TSV",
        "csv_output_delimiter": None,
        "exec_mode": "SINGLE",
        "join_type": "inner",
    }
    return payload, true_vids


def _poll_request(base_url, poll_uri, cert_path, timeout_seconds):
    headers = {"Content-Type": "application/json"}
    auth = HTTPKerberosAuth(mutual_authentication=OPTIONAL)
    start_time = time.time()

    while True:
        response = _request_with_ssl_fallback(
            "GET",
            base_url + poll_uri,
            headers=headers,
            auth=auth,
            cert_path=cert_path,
            timeout=(5, 500),
        )
        response.raise_for_status()
        payload = response.json()
        request_status = payload.get("request_status")

        if request_status == "COMPLETED":
            return payload
        if request_status in {"FAILED", "KILLED", "ABORTED"}:
            raise MidasExecutionError(payload.get("message") or json.dumps(payload))
        if time.time() - start_time > timeout_seconds:
            raise TimeoutError(f"MIDAS request did not complete within {timeout_seconds} seconds.")
        time.sleep(5)


def _download_output(base_url, output_uri, ticket, output_dir, cert_path, output_file_format):
    headers = {"Content-Type": "application/json"}
    auth = HTTPKerberosAuth(mutual_authentication=OPTIONAL)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    suffix = ".tsv" if str(output_file_format).upper() == "TSV" else ".csv"
    raw_output_path = output_dir / f"{ticket}{suffix}"

    response = _request_with_ssl_fallback(
        "GET",
        base_url + output_uri,
        headers=headers,
        auth=auth,
        cert_path=cert_path,
        timeout=(5, 3600),
        stream=True,
    )
    response.raise_for_status()

    content_type = str(response.headers.get("content-type") or "").lower()
    if "gzip" in content_type:
        compressed_path = output_dir / f"{ticket}{suffix}.gz"
        with compressed_path.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 64):
                if chunk:
                    handle.write(chunk)
        with gzip.open(compressed_path, "rb") as source, raw_output_path.open("wb") as target:
            target.write(source.read())
        compressed_path.unlink(missing_ok=True)
    else:
        with raw_output_path.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 64):
                if chunk:
                    handle.write(chunk)

    return raw_output_path


def fetch_class_data_from_vid_csv(
    vid_csv_path,
    query_template_path=DEFAULT_CLASS_SQL_TEMPLATE,
    output_dir=DEFAULT_CLASS_OUTPUT_DIR,
    cert_path=DEFAULT_CERT_PATH,
    base_url=DEFAULT_MIDAS_BASE_URL,
    endpoint=DEFAULT_MIDAS_ENDPOINT,
    caller_app="IOEClassFetch",
    vid_limit=None,
    timeout_seconds=900,
):
    cert_file = Path(cert_path)
    if not cert_file.exists():
        raise FileNotFoundError(f"MIDAS certificate file not found: {cert_file}")

    payload, true_vids = _build_payload(
        query_template_path=query_template_path,
        vid_csv_path=vid_csv_path,
        vid_limit=vid_limit,
        caller_app=caller_app,
    )

    headers = {"Content-Type": "application/json"}
    auth = HTTPKerberosAuth(mutual_authentication=OPTIONAL)
    response = _request_with_ssl_fallback(
        "POST",
        base_url + endpoint,
        headers=headers,
        data=json.dumps(payload),
        auth=auth,
        cert_path=cert_file,
        timeout=(5, 500),
    )

    if response.status_code != 202:
        raise MidasExecutionError(
            f"MIDAS submit failed with HTTP {response.status_code}: {response.text[:1000]}"
        )

    submit_payload = response.json()
    poll_uri = submit_payload.get("uri")
    if not poll_uri:
        raise MidasExecutionError(f"MIDAS submit response did not include a poll URI: {submit_payload}")

    completed_payload = _poll_request(
        base_url=base_url,
        poll_uri=poll_uri,
        cert_path=cert_file,
        timeout_seconds=timeout_seconds,
    )
    output_uri = completed_payload.get("uri")
    if not output_uri:
        raise MidasExecutionError(f"MIDAS completion response did not include an output URI: {completed_payload}")

    output_path = _download_output(
        base_url=base_url,
        output_uri=output_uri,
        ticket=payload["ticket"],
        output_dir=output_dir,
        cert_path=cert_file,
        output_file_format=payload["output_file_format"],
    )

    return {
        "ticket": payload["ticket"],
        "vid_count": len(true_vids),
        "vid_sample": true_vids[:5],
        "query_template": str(query_template_path),
        "output_path": str(output_path),
        "poll_uri": poll_uri,
        "output_uri": output_uri,
    }