import json
import os


def write_source_files(source, meta, base_name, save_metadata=True):
    from vlsg import OUT_DIR, fmt_text, sanitize_filename

    os.makedirs(OUT_DIR, exist_ok=True)
    safe_name = sanitize_filename(base_name)
    html_path = os.path.join(OUT_DIR, f"{safe_name}.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(fmt_text(source))

    json_path = None
    if save_metadata:
        json_path = os.path.join(OUT_DIR, f"{safe_name}.json")
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(meta, f, ensure_ascii=False, indent=2)

    return html_path, json_path


def run_save_source(tokens, state):
    from vlsg import p_err, p_ok, p_warn, sanitize_filename

    if state.get("source") is None or state.get("meta") is None:
        p_warn("[!] No extracted source in memory.")
        return

    target_name = state.get("name") or "page"
    save_metadata = True

    if len(tokens) == 2:
        pass
    elif len(tokens) == 4 and tokens[2].lower() == "as":
        target_name = sanitize_filename(tokens[3])
    elif (
        len(tokens) == 6
        and tokens[2].lower() == "as"
        and tokens[4].lower() == "metadata"
        and tokens[5].lower() in ("no", "false", "0")
    ):
        target_name = sanitize_filename(tokens[3])
        save_metadata = False
    elif (
        len(tokens) == 4
        and tokens[2].lower() == "metadata"
        and tokens[3].lower() in ("no", "false", "0")
    ):
        save_metadata = False
    else:
        p_warn("[!] Invalid syntax.")
        return

    try:
        html_path, json_path = write_source_files(
            state["source"], state["meta"], target_name, save_metadata=save_metadata
        )
        state["name"] = target_name
        if json_path:
            p_ok(f"[SAVED] {html_path} + {os.path.basename(json_path)}")
        else:
            p_ok(f"[SAVED] {html_path} (no metadata)")
    except OSError as e:
        p_err(f"[ERROR] Save failed: {e}")
