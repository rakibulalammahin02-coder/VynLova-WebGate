import sys


def run_exit(tokens):
    if len(tokens) != 1:
        from vlsg import p_warn
        p_warn("[!] Invalid syntax.")
        return
    sys.exit(0)
