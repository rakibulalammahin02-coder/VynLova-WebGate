from datetime import datetime
import json
import os


def run_save_source(tokens, state):
    from vlwg import (
        OUT_DIR,
        make_progress,
        p_err,
        p_ok,
        p_warn,
        sanitize_filename,
    )

    if not state.get("source"):
        p_warn("[!] Nothing extracted yet. Use: extract source <url>")
        return

    if len(tokens) == 2:
        base_name = sanitize_filename(state.get("name") or "page")
    elif len(tokens) == 3:
        base_name = sanitize_filename(tokens[2])
    else:
        p_warn("[!] Invalid syntax.")
        return

    bar = make_progress()
    try:
        bar.update(25, "Preparing SourceVault...")
        os.makedirs(OUT_DIR, exist_ok=True)
        out_path = os.path.join(OUT_DIR, f"{base_name}.html")
        meta_path = os.path.join(OUT_DIR, f"{base_name}.meta.json")

        bar.update(65, "Writing HTML file...")
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(state["source"])

        meta = dict(state.get("meta") or {})
        meta["saved_name"] = base_name
        meta["saved_file"] = out_path
        meta["saved_at"] = datetime.now().isoformat(timespec="seconds")

        bar.update(90, "Writing metadata...")
        with open(meta_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

        bar.done("Saved")
        p_ok(f"[SAVED] {out_path}")
    except OSError as e:
        bar.abort()
        p_err(f"[ERROR] {e}")
