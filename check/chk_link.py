from concurrent.futures import ThreadPoolExecutor, as_completed
import re
from urllib.parse import urljoin
import requests

ASSET_TAG_PATTERN = re.compile(
    r"""(?i)<(?:a|link|script|img|source|video|audio|iframe|form)\b[^>]*(?:href|src|action)\s*=\s*["']([^"']+)["']"""
)


def run_chk_link(target, state):
    from vlsg import (
        HEADERS,
        decode,
        fetch,
        make_progress,
        normalize_url,
        p_err,
        p_info,
        p_ok,
        p_out,
        p_warn,
        read_limited,
    )

    url = normalize_url(target)
    if not url:
        p_warn("[!] Invalid target.")
        return

    bar = make_progress()
    try:
        bar.update(10, "Fetching page...")
        resp = fetch(url, method="GET", allow_redirects=True, timeout=25)
        resp.raise_for_status()
        ctype = resp.headers.get("Content-Type", "")
        body = read_limited(resp, bar=bar, start_pct=15, end_pct=30)
        html_text = decode(body, ctype)
        base = resp.url or url

        raw_links = ASSET_TAG_PATTERN.findall(html_text)
        resolved = []
        seen = set()
        for item in raw_links:
            u = item.strip()
            if not u or u.startswith(("#", "javascript:", "mailto:", "tel:", "data:")):
                continue
            full = urljoin(base, u)
            if full not in seen:
                seen.add(full)
                resolved.append(full)

        if not resolved:
            bar.abort()
            p_warn("[!] No links or assets found.")
            return

        links_to_check = resolved[:60]
        total_links = len(links_to_check)

        def probe_link(link_url):
            try:
                r = requests.head(
                    link_url, headers=HEADERS, timeout=10, allow_redirects=True
                )
                if r.status_code in (405, 403, 400):
                    r = requests.get(
                        link_url,
                        headers=HEADERS,
                        timeout=10,
                        allow_redirects=True,
                        stream=True,
                    )
                return link_url, str(r.status_code)
            except requests.RequestException as exc:
                return link_url, f"ERR({type(exc).__name__})"

        results = {}
        completed = 0
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [pool.submit(probe_link, l) for l in links_to_check]
            for fut in as_completed(futures):
                l_url, status_str = fut.result()
                results[l_url] = status_str
                completed += 1
                pct = 30 + int((completed / total_links) * 70)
                bar.update(pct, f"Checking links ({completed}/{total_links})")

        bar.done("Links checked")
        p_out()
        p_info(f"[LINKS & ASSETS] {base} (checked {total_links}/{len(resolved)})")
        broken_count = 0
        for idx, l_url in enumerate(links_to_check, start=1):
            st = results.get(l_url, "UNKNOWN")
            is_bad = st.startswith(("4", "5", "ERR"))
            if is_bad:
                broken_count += 1
                p_err(f"  {idx}. [BROKEN {st}] {l_url}")
            else:
                p_ok(f"  {idx}. [OK {st}] {l_url}")
        p_info(f"[SUMMARY] Broken/Error: {broken_count} | Checked: {total_links}")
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
