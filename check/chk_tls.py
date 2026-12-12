import socket
import ssl


def run_chk_tls(target, state):
    from vlsg import make_progress, p_err, p_info, p_ok, p_out, p_warn
    from check.chk_ssl import get_cached_ssl_tls

    bar = make_progress()
    try:
        host, info, err = get_cached_ssl_tls(target, state, bar=bar)
        if err:
            bar.abort()
            p_warn(err)
            return

        p_out()
        p_info(f"[TLS] {info['host']} ({info['ip']})")
        p_ok(f"  Protocol: {info['tls_version']}")
        p_out(f"  Cipher Suite: {info['cipher_name']}")
        p_out(f"  Cipher Bits: {info['cipher_bits']}")
        p_out()

    except (socket.gaierror, socket.timeout, ssl.SSLError, OSError) as e:
        bar.abort()
        p_err(f"[ERROR] SSL/TLS check failed: {e}")
