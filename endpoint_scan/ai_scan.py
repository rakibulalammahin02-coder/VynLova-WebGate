import os
from google import genai
import requests


def find_endpoints_with_ai(base_url, source_text):
    from vlsg import AI_MODEL, fmt_text

    if not os.environ.get("GEMINI_API_KEY"):
        return None, "GEMINI_API_KEY environment variable not set."

    client = genai.Client()
    prompt = (
        f"Target / Base URL: {base_url}\n"
        "Analyze this source code (HTML, CSS, or JS) and find every URL, file path, "
        "asset, API route, form action, fetch/XHR/AJAX URL, or logic endpoint where data "
        "comes from (incoming: link, script, style, @import, url(), img, media, "
        "fetch/GET, websocket/event source) or goes to (outgoing: form action, "
        "fetch/POST/PUT/PATCH/DELETE, XHR send, sendBeacon, webhook/endpoint).\n"
        "Resolve relative paths against the Target / Base URL whenever possible.\n"
        "List each item clearly in plain text with direction [IN] or [OUT] and full URL.\n"
        "Do not add filler or markdown tables.\n\n"
        "SOURCE CODE:\n"
        f"{source_text[:28000]}"
    )

    interaction = client.interactions.create(
        model=AI_MODEL,
        input=prompt,
    )
    return fmt_text(interaction.output_text or ""), None


def run_ai_scan(tokens):
    from vlsg import (
        decode,
        fetch,
        make_progress,
        normalize_url,
        p_err,
        p_out,
        p_warn,
        read_limited,
    )

    if len(tokens) != 3:
        p_warn("[!] Invalid syntax.")
        return

    url = normalize_url(tokens[2])
    if not url:
        p_warn("[!] Invalid URL.")
        return

    bar = make_progress()
    try:
        bar.update(15, "Fetching target...")
        resp = fetch(url)
        resp.raise_for_status()

        ctype = resp.headers.get("Content-Type", "")
        body = read_limited(resp, bar=bar, start_pct=25, end_pct=55)

        bar.update(65, "Decoding source...")
        source = decode(body, ctype)

        bar.update(80, "AI scanning endpoints...")
        resolved_base = resp.url or url
        ai_out, err = find_endpoints_with_ai(resolved_base, source)
        if err:
            bar.abort()
            p_warn(f"[!] {err}")
            return

        bar.done("Scan complete")
        p_out()
        p_out(ai_out.strip())
        p_out()

    except requests.exceptions.Timeout:
        bar.abort()
        p_err("[ERROR] Connection timed out.")
    except requests.exceptions.HTTPError as e:
        bar.abort()
        p_err(f"[ERROR] HTTP Error: {e}")
    except requests.exceptions.ConnectionError:
        bar.abort()
        p_err("[ERROR] Unable to connect.")
    except Exception as e:
        bar.abort()
        p_err(f"[ERROR] {e}")
