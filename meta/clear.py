import sys


def run_clear(tokens):
    if len(tokens) > 1:
        from vlsg import p_warn
        p_warn("[!] Invalid syntax.")
        return
    sys.stdout.write("\033[H\033[2J\033[3J")
    sys.stdout.flush()
