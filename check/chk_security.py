import requests

SECURITY_HEADER_KEYS = [
    "Content-Security-Policy",
    "Strict-Transport-Security",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy",
    "Cross-Origin-Opener-Policy",
    "Cross-Origin-Resource-Policy",
    "Cross-Origin-Embedder-Policy",
]


def run_chk_security(target, state):
    from vlsg import make_progress, p_err, p_info, p_ok, p_out, p_warn
    from check.chk_header import get_cached_response

    bar = make_progress()
    try:
        url, entry, err = get_cached_response(target, state, bar=bar)
        if err:
            bar.abort()
            p_warn(err)
            return

        bar.update(85, "Auditing security headers...")
        resp = entry["resp"]
        final_url = resp.url or url
        https_ok = final_url.startswith("https://")
        lower_map = {k.lower(): v for k, v in resp.headers.items()}
        bar.done("Security audited")

        p_out()
        p_info(f"[SECURITY] {final_url}")
        if https_ok:
            p_ok("  HTTPS Enforced: YES")
        else:
            p_warn("  HTTPS Enforced: NO")

        for key in SECURITY_HEADER_KEYS:
            val = lower_map.get(key.lower())
            if val:
                p_ok(f"  [OK] {key}: {val}")
            else:
                p_warn(f"  [MISSING] {key}")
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
