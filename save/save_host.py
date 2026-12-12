import json
import os


def write_host_json(res, custom_name, bar=None):
    from vlsg import OUT_DIR, sanitize_filename

    if bar is not None:
        bar.update(80, "Writing host JSON...")
    os.makedirs(OUT_DIR, exist_ok=True)
    safe_name = sanitize_filename(custom_name)
    out_path = os.path.join(OUT_DIR, f"{safe_name}.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    return out_path


def run_save_host(tokens, state):
    from vlsg import make_progress, p_err, p_ok, p_warn
    from check.chk_host import display_host_result, run_host_detection

    if len(tokens) == 4 and tokens[2].lower() == "as":
        latest = state.get("last_host")
        if not latest:
            p_warn("[!] No host scan result in memory.")
            return
        bar = make_progress()
        try:
            bar.update(30, "Loading cached host data...")
            out_path = write_host_json(latest, tokens[3], bar=bar)
            bar.done("Host saved")
            p_ok(f"[SAVED] {out_path}")
        except OSError as e:
            bar.abort()
            p_err(f"[ERROR] Save failed: {e}")
        return

    if len(tokens) == 5 and tokens[3].lower() == "as":
        res, err = run_host_detection(tokens[2])
        if err:
            p_warn(err)
            return
        state["last_host"] = res
        bar = make_progress()
        try:
            out_path = write_host_json(res, tokens[4], bar=bar)
            bar.done("Host saved")
            display_host_result(res)
            p_ok(f"[SAVED] {out_path}")
        except OSError as e:
            bar.abort()
            p_err(f"[ERROR] Save failed: {e}")
        return

    p_warn("[!] Invalid syntax.")
