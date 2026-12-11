import os


def run_delete(tokens):
    from vlsg import OUT_DIR, list_vault_files, p_err, p_ok, p_warn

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
        deleted = 0
        for name in files:
            try:
                os.remove(os.path.join(OUT_DIR, name))
                deleted += 1
            except OSError as e:
                p_err(f"[ERROR] {name}: {e}")
        p_ok(f"[DELETED] {deleted} file(s)")
        return

    if arg.isdigit():
        idx = int(arg)
        if idx < 1 or idx > len(files):
            p_warn("[!] File number out of range.")
            return
        target_name = files[idx - 1]
        target_path = os.path.join(OUT_DIR, target_name)
        try:
            os.remove(target_path)
            p_ok(f"[DELETED] {target_name}")
        except OSError as e:
            p_err(f"[ERROR] {e}")
        return

    rel_name = os.path.basename(arg)
    target_path = os.path.join(OUT_DIR, rel_name)
    if not os.path.isfile(target_path):
        p_warn(f"[!] File not found: {rel_name}")
        return
    try:
        os.remove(target_path)
        p_ok(f"[DELETED] {rel_name}")
    except OSError as e:
        p_err(f"[ERROR] {e}")
