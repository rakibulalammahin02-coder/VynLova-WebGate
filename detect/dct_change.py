from datetime import datetime
import hashlib
import json
import os
import requests


def run_dct_change(tokens, state):
    from vlwg import (
        OUT_DIR,
        decode,
        fetch,
        make_progress,
        normalize_url,
        p_err,
        p_info,
        p_ok,
        p_warn,
        read_limited,
        sanitize_filename,
    )

    if len(tokens) < 3:
        p_warn("[!] Invalid syntax. Use: dct change <url>")
        return

    url = normalize_url(tokens[2])
    if not url:
        p_warn("[!] Invalid URL.")
        return

    snap_dir = os.path.join(OUT_DIR, "snapshots")
    base_name = sanitize_filename(url.replace("https://", "").replace("http://", ""))
    snap_path = os.path.join(snap_dir, f"{base_name}.json")

    bar = make_progress()
    try:
        bar.update(20, "Fetching current page...")
        resp = fetch(url)
        resp.raise_for_status()
        ctype = resp.headers.get("Content-Type", "")
        body = read_limited(resp, bar=bar, start_pct=20, end_pct=65)
        content = decode(body, ctype)

        bar.update(75, "Computing hash...")
        digest = hashlib.sha256(content.encode("utf-8", errors="replace")).hexdigest()
        line_count = len(content.splitlines())
        byte_count = len(body)

        bar.update(88, "Comparing snapshot...")
        os.makedirs(snap_dir, exist_ok=True)
        now_ts = datetime.now().isoformat(timespec="seconds")

        previous = None
        if os.path.isfile(snap_path):
            try:
                with open(snap_path, "r", encoding="utf-8") as f:
                    previous = json.load(f)
            except Exception:
                previous = None

        current_snap = {
            "url": url,
            "sha256": digest,
            "bytes": byte_count,
            "lines": line_count,
            "status": resp.status_code,
            "checked_at": now_ts,
        }

        with open(snap_path, "w", encoding="utf-8") as f:
            json.dump(current_snap, f, ensure_ascii=False, indent=2)

        state["last_change"] = current_snap
        bar.done("Change check done")

        p_out_info = p_info
        p_out_info(f"[CHANGE DETECT] {url}")
        if not previous:
            p_ok("  Status: Baseline snapshot created.")
        elif previous.get("sha256") == digest:
            p_ok(f"  Status: No change detected (since {previous.get('checked_at', 'N/A')}).")
        else:
            p_warn(f"  Status: Content CHANGED! (Previous: {previous.get('checked_at', 'N/A')})")
            p_out_info(
                f"  Size: {previous.get('bytes', 0)}B -> {byte_count}B | "
                f"Lines: {previous.get('lines', 0)} -> {line_count}"
            )

    except requests.exceptions.Timeout:
        bar.abort()
        p_err("[ERROR] Connection timed out.")
    except Exception as e:
        bar.abort()
        p_err(f"[ERROR] {e}")
