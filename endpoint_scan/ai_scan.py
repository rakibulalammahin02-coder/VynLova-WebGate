import json
import os
import re
from urllib.parse import urljoin, urlparse
from google import genai


def extract_page_signals(html_text, base_url):
    text = html_text or ""
    links = []
    scripts = []
    forms = []

    for m in re.finditer(
        r"""<a\b[^>]*\bhref\s*=\s*["']([^"']+)["']""", text, re.IGNORECASE
    ):
        href = m.group(1).strip()
        if href and not href.startswith(("#", "javascript:", "mailto:", "tel:")):
            full = urljoin(base_url, href)
            if full not in links:
                links.append(full)

    for m in re.finditer(
        r"""<script\b[^>]*\bsrc\s*=\s*["']([^"']+)["']""", text, re.IGNORECASE
    ):
        src = m.group(1).strip()
        if src:
            full = urljoin(base_url, src)
            if full not in scripts:
                scripts.append(full)

    for m in re.finditer(
        r"""<form\b([^>]*)>""", text, re.IGNORECASE
    ):
        attrs = m.group(1)
        act_m = re.search(r"""\baction\s*=\s*["']([^"']*)["']""", attrs, re.IGNORECASE)
        met_m = re.search(r"""\bmethod\s*=\s*["']([^"']*)["']""", attrs, re.IGNORECASE)
        forms.append(
            {
                "action": urljoin(base_url, act_m.group(1).strip()) if act_m and act_m.group(1).strip() else base_url,
                "method": (met_m.group(1).strip().upper() if met_m and met_m.group(1).strip() else "GET"),
            }
        )

    api_paths = []
    for m in re.finditer(
        r"""["'](/api/[A-Za-z0-9_./:-]+|https?://[^"'\s]+/api/[A-Za-z0-9_./:-]+)["']""",
        text,
    ):
        candidate = m.group(1)
        full = urljoin(base_url, candidate)
        if full not in api_paths:
            api_paths.append(full)

    return {
        "base_url": base_url,
        "links": links[:60],
        "scripts": scripts[:40],
        "forms": forms[:20],
        "api_hints": api_paths[:40],
    }


def run_ai_scan(tokens, state):
    from vlwg import (
        AI_MODEL,
        decode,
        fetch,
        fmt_text,
        make_progress,
        normalize_url,
        p_err,
        p_info,
        p_out,
        p_warn,
        read_limited,
    )

    if len(tokens) < 3:
        p_warn("[!] Invalid syntax. Use: endpoint scan <url>")
        return

    url = normalize_url(tokens[2])
    if not url:
        p_warn("[!] Invalid URL.")
        return

    if not os.environ.get("GEMINI_API_KEY"):
        p_warn("[!] GEMINI_API_KEY environment variable not set.")
        return

    bar = make_progress()
    try:
        bar.update(20, "Fetching target...")
        resp = fetch(url)
        resp.raise_for_status()
        ctype = resp.headers.get("Content-Type", "")
        body = read_limited(resp, bar=bar, start_pct=20, end_pct=55)
        html_text = decode(body, ctype)

        bar.update(65, "Extracting endpoints & signals...")
        signals = extract_page_signals(html_text, resp.url or url)
        parsed_host = urlparse(resp.url or url).netloc

        bar.update(82, "Running AI endpoint analysis...")
        client = genai.Client()
        prompt = (
            f"Target: {resp.url or url} (Host: {parsed_host})\n"
            "Analyze the extracted links, scripts, forms, and API hints from this page.\n"
            "List notable endpoints/routes/API paths, categorize them concisely, and note "
            "any observable client-side exposure or structure observations in plain text.\n\n"
            f"{json.dumps(signals, ensure_ascii=False)}"
        )
        interaction = client.interactions.create(
            model=AI_MODEL,
            input=prompt,
        )
        result_text = fmt_text((interaction.output_text or "").strip())

        bar.done("AI scan complete")
        p_out()
        p_info(f"[ENDPOINT AI SCAN] {resp.url or url}")
        p_out(result_text or "[!] Empty response from AI.")
        p_out()

    except Exception as e:
        bar.abort()
        p_err(f"[ERROR] {e}")
