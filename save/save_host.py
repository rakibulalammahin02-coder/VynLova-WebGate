from datetime import datetime
import json
import os


def run_save_host(tokens, state):
    from vlwg import (
        OUT_DIR,
        make_progress,
        p_err,
        p_ok,
        p_warn,
        sanitize_filename,
    )

    host_data = state.get("last_host")
    if not host_data:
        p_warn("[!] No host result in memory. Run: chk host <domain>")
        return

    default_base = sanitize_filename(f"host_{host_data.get('domain', 'target')}")
    if len(tokens) == 2:
        base_name = default_base
    elif len(tokens) == 3:
        base_name = sanitize_filename(tokens[2])
    else:
        p_warn("[!] Invalid syntax.")
        return

    bar = make_progress()
    try:
        bar.update(30, "Preparing host report...")
        os.makedirs(OUT_DIR, exist_ok=True)
        out_path = os.path.join(OUT_DIR, f"{base_name}.json")

        payload = dict(host_data)
        payload["saved_at"] = datetime.now().isoformat(timespec="seconds")

        bar.update(75, "Writing JSON file...")
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)

        bar.done("Host saved")
        p_ok(f"[SAVED] {out_path}")
    except OSError as e:
        bar.abort()
        p_err(f"[ERROR] {e}")
