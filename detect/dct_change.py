import difflib
import hashlib
import os
from urllib.parse import urlparse
import requests


def run_dct_change(tokens):
    # Expected: dct change <domain/url>
    from vlsg import (
        OUT_DIR,
        decode,
        fetch,
        fmt_text,
        normalize_url,
        p_err,
        p_info,
        p_ok,
        p_out,
        p_warn,
        read_limited,
        sanitize_filename,
    )

    if len(tokens) != 3 or tokens[1].lower() != "change":
        p_warn("[!] Invalid syntax.")
        return

    url = normalize_url(tokens[2])
    if not url:
        p_warn("[!] Invalid domain/URL.")
        return

    host = urlparse(url).hostname or "target"
    base_name = sanitize_filename(host)
    snap_dir = os.path.join(OUT_DIR, "snapshots")
    os.makedirs(snap_dir, exist_ok=True)
    snap_path = os.path.join(snap_dir, f"{base_name}.last.html")
    vault_html = os.path.join(OUT_DIR, f"{base_name}.html")

    try:
        resp = fetch(url, method="GET", allow_redirects=True, timeout=25)
        resp.raise_for_status()
        ctype = resp.headers.get("Content-Type", "")
        body = read_limited(resp)
        current_source = decode(body, ctype)
        current_lines = current_source.splitlines()
        current_hash = hashlib.sha256(current_source.encode("utf-8")).hexdigest()[:12]

        baseline_path = None
        if os.path.isfile(snap_path):
            baseline_path = snap_path
        elif os.path.isfile(vault_html):
            baseline_path = vault_html

        p_out()
        if not baseline_path:
            with open(snap_path, "w", encoding="utf-8") as f:
                f.write(current_source)
            p_ok(
                f"[BASELINE CREATED] {snap_path} "
                f"(hash: {current_hash}, lines: {len(current_lines)})"
            )
            p_out()
            return

        with open(baseline_path, "r", encoding="utf-8", errors="replace") as f:
            old_source = fmt_text(f.read())

        old_lines = old_source.splitlines()
        old_hash = hashlib.sha256(old_source.encode("utf-8")).hexdigest()[:12]

        if old_hash == current_hash:
            p_info(f"[NO CHANGE] {host} | hash: {current_hash} | lines: {len(current_lines)}")
        else:
            diff_lines = list(
                difflib.unified_diff(
                    old_lines,
                    current_lines,
                    fromfile=os.path.basename(baseline_path),
                    tofile="live",
                    lineterm="",
                )
            )
            added = sum(
                1 for l in diff_lines if l.startswith("+") and not l.startswith("+++")
            )
            removed = sum(
                1 for l in diff_lines if l.startswith("-") and not l.startswith("---")
            )
            p_warn(
                f"[CHANGED] {host} | old: {old_hash} -> new: {current_hash} "
                f"| +{added} / -{removed} lines"
            )
            for line in diff_lines[:80]:
                p_out(f"  {line}")
            if len(diff_lines) > 80:
                p_out(f"  ... ({len(diff_lines) - 80} more diff lines omitted)")

        with open(snap_path, "w", encoding="utf-8") as f:
            f.write(current_source)
        p_ok(f"[SNAPSHOT UPDATED] {snap_path}")
        p_out()

    except requests.exceptions.Timeout:
        p_err("[ERROR] Connection timed out.")
    except requests.exceptions.HTTPError as e:
        p_err(f"[ERROR] HTTP Error: {e}")
    except requests.exceptions.ConnectionError:
        p_err("[ERROR] Unable to connect.")
    except Exception as e:
        p_err(f"[ERROR] {e}")
