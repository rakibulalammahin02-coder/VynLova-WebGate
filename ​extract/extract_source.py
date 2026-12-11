from datetime import datetime
from urllib.parse import urlparse
import requests


def run_extract_source(tokens, state):
    # Expected: extract source <url> [as <name>]
    from vlsg import (
        APP_NAME,
        VERSION,
        decode,
        fetch,
        normalize_url,
        p_err,
        p_ok,
        p_warn,
        read_limited,
        sanitize_filename,
    )

    if len(tokens) < 3:
        p_warn("[!] Invalid syntax.")
        return

    url = normalize_url(tokens[2])
    if not url:
        p_warn("[!] Invalid URL.")
        return

    default_name = sanitize_filename(urlparse(url).netloc or "page")
    target_name = default_name

    if len(tokens) >= 5 and tokens[3].lower() == "as":
        target_name = sanitize_filename(tokens[4])
    elif len(tokens) > 3:
        p_warn("[!] Invalid syntax.")
        return

    try:
        resp = fetch(url)
        resp.raise_for_status()

        ctype = resp.headers.get("Content-Type", "")
        body = read_limited(resp)
        source = decode(body, ctype)

        meta = {
            "url": url,
            "status": resp.status_code,
            "content_type": ctype or "unknown",
            "bytes": len(body),
            "lines": len(source.splitlines()),
            "fetched_at": datetime.now().isoformat(timespec="seconds"),
            "app": f"{APP_NAME} {VERSION}",
        }

        state["source"] = source
        state["meta"] = meta
        state["name"] = target_name

        p_ok(
            f"[OK] Extracted ({resp.status_code}) | "
            f"{len(source.splitlines())} lines | name: {target_name}"
        )

    except requests.exceptions.Timeout:
        p_err("[ERROR] Connection timed out.")
    except requests.exceptions.HTTPError as e:
        p_err(f"[ERROR] HTTP Error: {e}")
    except requests.exceptions.ConnectionError:
        p_err("[ERROR] Unable to connect.")
    except Exception as e:
        p_err(f"[ERROR] {e}")
