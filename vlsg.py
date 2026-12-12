#!/usr/bin/env python3
"""VynLova WebGate — Modular CLI Index."""
from datetime import datetime
import os
import re
import shlex
import sys
import time
import unicodedata
from urllib.parse import urlparse
import requests

APP_NAME = "VynLova WebGate"
DEVELOPED_BY = "VynLova"
DEVELOPER = "Rakibul Alam Mahin"
VERSION = "3.2.0"
OUT_DIR = os.path.expanduser("~/SourceVault")
MAX_BYTES = 8 * 1024 * 1024
AI_MODEL = "gemini-3.5-flash-lite"

USE_COLOR = sys.stdout.isatty() and os.environ.get("TERM") != "dumb"

C_RESET = "\033[0m" if USE_COLOR else ""
C_GREEN = "\033[92m" if USE_COLOR else ""
C_CYAN = "\033[96m" if USE_COLOR else ""
C_YELLOW = "\033[93m" if USE_COLOR else ""
C_RED = "\033[91m" if USE_COLOR else ""
C_DIM = "\033[90m" if USE_COLOR else ""

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Linux; Android 14; Pixel 8) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/122.0 Mobile Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def fmt_text(value):
    return unicodedata.normalize("NFC", str(value))


def p_out(value="", color=""):
    text = fmt_text(value)
    if color and USE_COLOR:
        print(f"{color}{text}{C_RESET}")
    else:
        print(text)


def p_ok(msg):
    p_out(msg, C_GREEN)


def p_info(msg):
    p_out(msg, C_CYAN)


def p_warn(msg):
    p_out(msg, C_YELLOW)


def p_err(msg):
    p_out(msg, C_RED)


def progress(percent, label="", width=20, finish=False):
    try:
        from detect.dct_progress import show_progress

        show_progress(percent, label=label, width=width, finish=finish)
    except ModuleNotFoundError:
        pass


def make_progress(width=20):
    try:
        from detect.dct_progress import ProgressTracker

        return ProgressTracker(width=width)
    except ModuleNotFoundError:
        class _DummyProgress:
            def update(self, *a, **kw):
                pass

            def step(self, *a, **kw):
                pass

            def done(self, *a, **kw):
                pass

            def abort(self):
                pass

        return _DummyProgress()


def normalize_url(raw_url):
    url = raw_url.strip()
    if not url:
        return None
    if not url.startswith(("https://", "http://")):
        url = "https://" + url
    host = urlparse(url).hostname or ""
    if host != "localhost" and "." not in host:
        return None
    return url


def extract_host(raw_target):
    t = raw_target.strip()
    if not t:
        return None
    if "://" in t:
        host = urlparse(t).hostname
    else:
        host = urlparse("https://" + t).hostname
    if not host:
        return None
    if host != "localhost" and "." not in host:
        return None
    return host


def sanitize_filename(name):
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", name.strip())[:60]
    for ext in (".html", ".json"):
        if cleaned.endswith(ext):
            cleaned = cleaned[: -len(ext)]
    return cleaned or "page"


def list_vault_files():
    if not os.path.isdir(OUT_DIR):
        return []
    return sorted(
        name
        for name in os.listdir(OUT_DIR)
        if os.path.isfile(os.path.join(OUT_DIR, name))
    )


def fetch(url, tries=3, method="GET", allow_redirects=True, timeout=25):
    last = None
    for i in range(tries):
        try:
            if method.upper() == "HEAD":
                return requests.head(
                    url,
                    headers=HEADERS,
                    timeout=timeout,
                    allow_redirects=allow_redirects,
                )
            return requests.get(
                url,
                headers=HEADERS,
                timeout=timeout,
                allow_redirects=allow_redirects,
                stream=(method.upper() == "GET"),
            )
        except requests.RequestException as e:
            last = e
            if i < tries - 1:
                time.sleep(1.2 * (i + 1))
    raise last


def read_limited(resp, bar=None, start_pct=40, end_pct=85):
    buf, total = [], 0
    try:
        content_len = int(resp.headers.get("Content-Length", 0))
    except ValueError:
        content_len = 0

    for chunk in resp.iter_content(65536):
        buf.append(chunk)
        total += len(chunk)
        if bar is not None:
            if content_len > 0:
                ratio = min(1.0, total / content_len)
            else:
                ratio = min(1.0, total / (256 * 1024))
            pct = start_pct + int((end_pct - start_pct) * ratio)
            bar.update(pct, f"Downloading ({total // 1024} KB)")
        if total >= MAX_BYTES:
            if bar is not None:
                bar.abort()
            p_warn(f"[!] {MAX_BYTES // 1048576} MB cap hit, truncated.")
            break
    return b"".join(buf)


def detect_encoding(body, ctype):
    m = re.search(r"charset=[\"']?([\w\-]+)", ctype, re.I)
    if m:
        return m.group(1)
    m = re.search(rb"<meta[^>]+charset=[\"']?([\w\-]+)", body[:4096], re.I)
    if m:
        return m.group(1).decode("ascii", "ignore")
    try:
        from charset_normalizer import from_bytes

        best = from_bytes(body).best()
        if best and best.encoding:
            return best.encoding
    except Exception:
        pass
    return "utf-8"


def decode(body, ctype):
    enc = detect_encoding(body, ctype)
    if enc.lower() in ("iso-8859-1", "latin-1"):
        enc = "utf-8"
    try:
        return fmt_text(body.decode(enc, errors="replace"))
    except LookupError:
        return fmt_text(body.decode("utf-8", errors="replace"))


def parse_multi_chk(tokens):
    if len(tokens) < 3:
        return None, None
    raw_items = []
    for tok in tokens[1:-1]:
        for part in tok.split(","):
            clean = part.strip().lower()
            if clean and clean != "and":
                alias = "tls" if clean == "tsl" else clean
                if alias not in raw_items:
                    raw_items.append(alias)
    target = tokens[-1]
    if not raw_items or not target:
        return None, None
    return raw_items, target


def dispatch_chk(tokens, state):
    checks, target = parse_multi_chk(tokens)
    if not checks:
        p_warn("[!] Invalid syntax.")
        return

    try:
        from check.chk_header import run_chk_header
        from check.chk_security import run_chk_security
        from check.chk_ssl import run_chk_ssl
        from check.chk_tls import run_chk_tls
        from check.chk_link import run_chk_link
        from check.chk_host import run_chk_host
    except ModuleNotFoundError as exc:
        p_err(f"[!] Missing check module: {exc.name}")
        return

    handlers = {
        "header": lambda t: run_chk_header(t, state),
        "security": lambda t: run_chk_security(t, state),
        "ssl": lambda t: run_chk_ssl(t, state),
        "tls": lambda t: run_chk_tls(t, state),
        "link": lambda t: run_chk_link(t, state),
        "host": lambda t: run_chk_host(t, state),
    }

    for item in checks:
        if item not in handlers:
            p_warn(f"[!] Unknown check: {item}")
            return

    total_checks = len(checks)
    for idx, item in enumerate(checks, start=1):
        if total_checks > 1:
            p_info(f"[{idx}/{total_checks}] Running check: {item}")
        handlers[item](target)


def prompt_str():
    now_hm = datetime.now().strftime("%H:%M")
    if USE_COLOR:
        return f"{C_DIM}[{now_hm}]{C_RESET} {C_GREEN}VLWG>>>{C_RESET}"
    return "VLWG>>>"


def safe_call(fn, *args):
    try:
        return fn(*args)
    except ModuleNotFoundError as exc:
        p_err(f"[!] Missing module: {exc.name}")


def main():
    try:
        from meta.clear import run_clear

        safe_call(run_clear, [])
    except ModuleNotFoundError:
        pass

    state = {
        "source": None,
        "meta": None,
        "name": None,
        "last_host": None,
        "last_resp": {},
        "last_ssl": {},
    }

    while True:
        try:
            raw = input(prompt_str()).strip()
        except (KeyboardInterrupt, EOFError):
            print()
            sys.exit(0)

        if not raw:
            continue

        try:
            tokens = shlex.split(raw)
        except ValueError:
            p_warn("[!] Invalid command format.")
            continue

        cmd = tokens[0].lower()

        if cmd == "exit":
            from meta.exit import run_exit

            safe_call(run_exit, tokens)
        elif cmd == "clear":
            from meta.clear import run_clear

            safe_call(run_clear, tokens)
        elif cmd == "about":
            from meta.about import run_about

            safe_call(run_about, tokens)
        elif cmd == "chk":
            dispatch_chk(tokens, state)
        elif cmd == "extract" and len(tokens) >= 2 and tokens[1].lower() == "source":
            from extract.extract_source import run_extract_source

            safe_call(run_extract_source, tokens, state)
        elif cmd == "save":
            if len(tokens) >= 2 and tokens[1].lower() == "source":
                from save.save_source import run_save_source

                safe_call(run_save_source, tokens, state)
            elif len(tokens) >= 2 and tokens[1].lower() == "host":
                from save.save_host import run_save_host

                safe_call(run_save_host, tokens, state)
            else:
                p_warn("[!] Invalid syntax.")
        elif cmd == "view":
            from file_manager.view import run_view

            safe_call(run_view, tokens)
        elif cmd == "delete":
            from file_manager.delete import run_delete

            safe_call(run_delete, tokens)
        elif cmd == "ai" and len(tokens) >= 2 and tokens[1].lower() == "scan":
            from endpoint_scan.ai_scan import run_ai_scan

            safe_call(run_ai_scan, tokens)
        elif cmd == "dct" and len(tokens) >= 2 and tokens[1].lower() == "change":
            from detect.dct_change import run_dct_change

            safe_call(run_dct_change, tokens)
        else:
            p_warn("[!] Unknown command.")


if __name__ == "__main__":
    main()
