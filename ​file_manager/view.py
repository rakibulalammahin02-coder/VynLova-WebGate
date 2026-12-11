import os


def run_view(tokens):
    from vlsg import OUT_DIR, list_vault_files, p_err, p_info, p_out, p_warn

    if len(tokens) == 1:
        if not os.path.isdir(OUT_DIR):
            p_warn("[!] SourceVault directory not found.")
            return
        try:
            files = list_vault_files()
        except OSError as e:
            p_err(f"[ERROR] {e}")
            return

        if not files:
            p_warn("[!] No files found in SourceVault.")
            return

        for idx, name in enumerate(files, start=1):
            p_info(f"{idx}. {name}")
        return

    if len(tokens) == 2:
        rel_name = os.path.basename(tokens[1])
        target_path = os.path.join(OUT_DIR, rel_name)
        if not os.path.isfile(target_path):
            p_warn(f"[!] File not found: {rel_name}")
            return
        try:
            with open(target_path, "r", encoding="utf-8", errors="replace") as f:
                p_out(f.read())
        except OSError as e:
            p_err(f"[ERROR] {e}")
        return

    p_warn("[!] Invalid syntax.")
