import time
import requests


def get_cached_response(target, state):
    from vlsg import fetch, normalize_url

    url = normalize_url(target)
    if not url:
        return None, None, "[!] Invalid target."

    cache = state.setdefault("last_resp", {})
    cached = cache.get(url)
    if cached and (time.monotonic() - cached["ts"]) < 15:
        return url, cached, None

    t0 = time.perf_counter()
    resp = fetch(url, method="GET", allow_redirects=True, timeout=25)
    elapsed_ms = int((time.perf_counter() - t0) * 1000)

    entry = {
        "resp": resp,
        "elapsed_ms": elapsed_ms,
        "ts": time.monotonic(),
    }
    cache[url] = entry
    return url, entry, None


def run_chk_header(target, state):
    from vlsg import p_err, p_info, p_out, p_warn

    try:
        url, entry, err = get_cached_response(target, state)
        if err:
            p_warn(err)
            return

        resp = entry["resp"]
        elapsed_ms = entry["elapsed_ms"]
        final_url = resp.url or url

        p_out()
        p_info(f"[PROBE] {url} -> {resp.status_code} ({elapsed_ms} ms)")
        p_info(f"[HEADERS] {final_url} ({resp.status_code})")
        if not resp.headers:
            p_warn("  No response headers.")
        else:
            for k, v in resp.headers.items():
                p_out(f"  {k}: {v}")
        p_out()

    except requests.exceptions.Timeout:
        p_err("[ERROR] Connection timed out.")
    except requests.exceptions.ConnectionError:
        p_err("[ERROR] Unable to connect.")
    except Exception as e:
        p_err(f"[ERROR] {e}")
