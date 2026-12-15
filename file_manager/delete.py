import os


def run_delete(tokens):
    from vlsg import OUT_DIR, list_vault_files, make_progress, p_err, p_ok, p_warn

    if len(tokens) != 2:
        p_warn("[!] Invalid syntax.")
        return

    arg = tokens[1].strip()
    if arg.startswith("(") and arg.endswith(")") and len(arg) > 2:
        arg = arg[1:-1].strip()

    if not os.path.isdir(OUT_DIR):
        p_warn("[!] SourceVault directory not found.")
        return

    try:
        files = list_vault_files()
    except OSError as e:
        p_err(f"[ERROR] {e}")
        return

    if arg.lower() == "all":
        if not files:
            p_warn("[!] No files to delete.")
            return

        bar = make_progress()
        deleted = 0
        total = len(files)
        try:
            for idx, name in enumerate(files, start=1):
                try:
                    os.remove(os.path.join(OUT_DIR, name))
                    deleted += 1
                except OSError as e:
                    p_err(f"[ERROR] {name}: {e}")
                pct = int((idx / total) * 100)
                bar.update(pct, f"Deleting ({idx}/{total})")
            bar.done("Delete complete")
            p_ok(f"[DELETED] {deleted} file(s)")
        except Exception as e:
            bar.abort()
            p_err(f"[ERROR] {e}")
        return

    if arg.isdigit():
        idx = int(arg)
        if idx < 1 or idx > len(files):
            p_warn("[!] File number out of range.")
            return
        target_name = files[idx - 1]
        target_path = os.path.join(OUT_DIR, target_name)
        bar = make_progress()
        try:
            bar.update(50, f"Deleting {target_name}...")
            os.remove(target_path)
            bar.done("Deleted")
            p_ok(f"[DELETED] {target_name}")
        except OSError as e:
            bar.abort()
            p_err(f"[ERROR] {e}")
        return

    rel_name = os.path.basename(arg)
    target_path = os.path.join(OUT_DIR, rel_name)
    if not os.path.isfile(target_path):
        p_warn(f"[!] File not found: {rel_name}")
        return

    bar = make_progress()
    try:
        bar.update(50, f"Deleting {rel_name}...")
        os.remove(target_path)
        bar.done("Deleted")
        p_ok(f"[DELETED] {rel_name}")
    except OSError as e:
        bar.abort()
        p_err(f"[ERROR] {e}")
