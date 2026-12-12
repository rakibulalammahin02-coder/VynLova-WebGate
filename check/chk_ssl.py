from datetime import datetime, timezone
import socket
import ssl
import time


def fetch_ssl_tls_bundle(host, port=443, timeout=12, bar=None):
    ctx = ssl.create_default_context()
    sock = None
    ssock = None
    try:
        if bar is not None:
            bar.update(25, "Connecting TLS socket...")
        sock = socket.create_connection((host, port), timeout=timeout)
        peer_ip = sock.getpeername()[0]

        if bar is not None:
            bar.update(55, "Handshaking certificate...")
        ssock = ctx.wrap_socket(sock, server_hostname=host)
        cert = ssock.getpeercert() or {}
        tls_version = ssock.version() or "N/A"
        cipher = ssock.cipher()
    finally:
        if ssock is not None:
            try:
                ssock.close()
            except OSError:
                pass
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass

    if bar is not None:
        bar.update(80, "Parsing certificate details...")
    subject = {}
    for item in cert.get("subject", ()):
        for k, v in item:
            subject[k] = v

    issuer = {}
    for item in cert.get("issuer", ()):
        for k, v in item:
            issuer[k] = v

    san_list = [v for t, v in cert.get("subjectAltName", ()) if t == "DNS"]

    not_before_str = cert.get("notBefore", "")
    not_after_str = cert.get("notAfter", "")
    days_left = None
    try:
        exp_dt = datetime.strptime(not_after_str, "%b %d %H:%M:%S %Y %Z").replace(
            tzinfo=timezone.utc
        )
        now_dt = datetime.now(timezone.utc)
        days_left = (exp_dt - now_dt).days
    except Exception:
        pass

    return {
        "host": host,
        "ip": peer_ip,
        "subject_cn": subject.get("commonName", "N/A"),
        "issuer_o": issuer.get("organizationName") or issuer.get("commonName", "N/A"),
        "not_before": not_before_str or "N/A",
        "not_after": not_after_str or "N/A",
        "days_left": days_left,
        "serial": cert.get("serialNumber", "N/A"),
        "san": san_list[:12],
        "tls_version": tls_version,
        "cipher_name": cipher[0] if cipher else "N/A",
        "cipher_proto": cipher[1] if cipher and len(cipher) > 1 else "N/A",
        "cipher_bits": cipher[2] if cipher and len(cipher) > 2 else "N/A",
    }


def get_cached_ssl_tls(target, state, bar=None):
    from vlsg import extract_host

    host = extract_host(target)
    if not host:
        return None, None, "[!] Invalid domain."

    cache = state.setdefault("last_ssl", {})
    cached = cache.get(host)
    if cached and (time.monotonic() - cached["ts"]) < 15:
        if bar is not None:
            bar.done("Cached SSL/TLS")
        return host, cached["info"], None

    info = fetch_ssl_tls_bundle(host, port=443, timeout=12, bar=bar)
    cache[host] = {"info": info, "ts": time.monotonic()}
    if bar is not None:
        bar.done("SSL/TLS verified")
    return host, info, None


def run_chk_ssl(target, state):
    from vlsg import make_progress, p_err, p_info, p_ok, p_out, p_warn

    bar = make_progress()
    try:
        host, info, err = get_cached_ssl_tls(target, state, bar=bar)
        if err:
            bar.abort()
            p_warn(err)
            return

        p_out()
        p_info(f"[SSL] {info['host']} ({info['ip']})")
        p_out(f"  Common Name: {info['subject_cn']}")
        p_out(f"  Issuer: {info['issuer_o']}")
        p_out(f"  Valid From: {info['not_before']}")
        p_out(f"  Valid Until: {info['not_after']}")
        if info["days_left"] is not None:
            if info["days_left"] <= 15:
                p_warn(f"  Days Remaining: {info['days_left']}")
            else:
                p_ok(f"  Days Remaining: {info['days_left']}")
        p_out(f"  Serial: {info['serial']}")
        if info["san"]:
            p_out(f"  SAN ({len(info['san'])}): {', '.join(info['san'])}")
        p_out()

    except (socket.gaierror, socket.timeout, ssl.SSLError, OSError) as e:
        bar.abort()
        p_err(f"[ERROR] SSL/TLS check failed: {e}")
