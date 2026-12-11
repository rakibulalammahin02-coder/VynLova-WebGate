def run_about(tokens):
    if len(tokens) != 1:
        from vlsg import p_warn
        p_warn("[!] Invalid syntax.")
        return

    from vlsg import AI_MODEL, APP_NAME, DEVELOPED_BY, DEVELOPER, VERSION, p_info, p_out

    p_out()
    p_info(f"Name         : {APP_NAME} (v{VERSION})")
    p_out(f"Developed by : {DEVELOPED_BY}")
    p_out(f"Developer    : {DEVELOPER}")
    p_out(f"AI Model     : {AI_MODEL}")
    p_out()
