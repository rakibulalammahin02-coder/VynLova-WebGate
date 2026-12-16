import time
import requests


def get_cached_response(target, state, bar=None):
    from vlwg import fetch, normalize_url

    url = normalize_url(target)
    if not url:
        return None, None, "[!] Invalid target."

    cache = state.setdefault("last_resp", {})
    cached = cache.get(url)
    if cached and (time.monotonic() - cached["ts"]) < 15:
        if bar is not None:
            bar.done("Cached response")
        return url, cached, None

    if bar is not None:
        bar.update(25, "Connecting...")
    t0 = time.perf_counter()
    resp = fetch(url, method="GET", allow_redirects=True, timeout=25)
    elapsed_ms = int((time.perf_counter() - t0) * 1000)

    if bar is not None:
        bar.update(75, "Parsing headers...")
    entry = {
        "resp": resp,
        "elapsed_ms": elapsed_ms,
        "ts": time.monotonic(),
    }
    cache[url] = entry
    if bar is not None:
        bar.done("Headers ready")
    return url, entry, None


def run_chk_header(target, state):
    from vlsg import make_progress, p_err, p_info, p_out, p_warn

    bar = make_progress()
    try:
        url, entry, err = get_cached_response(target, state, bar=bar)
        if err:
            bar.abort()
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
        bar.abort()
        p_err("[ERROR] Connection timed out.")
    except requests.exceptions.ConnectionError:
        bar.abort()
        p_err("[ERROR] Unable to connect.")
    except Exception as e:
        bar.abort()
        p_err(f"[ERROR] {e}")
