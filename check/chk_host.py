from datetime import datetime
import json
import os
import socket
from google import genai
import requests


def get_dns_clues(host):
    dns_data = {"a": [], "aaaa": [], "ns": [], "cname": []}
    try:
        infos = socket.getaddrinfo(host, None)
        for info in infos:
            ip = info[4][0]
            if ":" in ip and ip not in dns_data["aaaa"]:
                dns_data["aaaa"].append(ip)
            elif ":" not in ip and ip not in dns_data["a"]:
                dns_data["a"].append(ip)
    except OSError:
        pass

    try:
        import dns.resolver  # type: ignore

        for rtype in ("A", "AAAA", "NS", "CNAME"):
            try:
                ans = dns.resolver.resolve(host, rtype, lifetime=4.0)
                vals = [
                    str(r.target).rstrip(".") if rtype in ("NS", "CNAME") else str(r)
                    for r in ans
                ]
                dns_data[rtype.lower()] = vals
            except Exception:
                pass
    except ImportError:
        for rtype in ("A", "AAAA", "NS", "CNAME"):
            try:
                r = requests.get(
                    "https://dns.google/resolve",
                    params={"name": host, "type": rtype},
                    timeout=6,
                )
                if r.status_code == 200:
                    data = r.json()
                    answers = data.get("Answer") or []
                    vals = [
                        str(a.get("data", "")).rstrip(".")
                        for a in answers
                        if a.get("data")
                    ]
                    if vals:
                        dns_data[rtype.lower()] = vals
            except Exception:
                pass

    return dns_data


def get_ip_asn_info(ip_addr):
    if not ip_addr:
        return {}
    try:
        r = requests.get(f"https://ipwho.is/{ip_addr}", timeout=8)
        if r.status_code == 200:
            d = r.json()
            if d.get("success") is not False:
                conn = d.get("connection") or {}
                return {
                    "ip": ip_addr,
                    "asn": conn.get("asn") or d.get("asn") or "N/A",
                    "org": conn.get("org") or d.get("org") or "N/A",
                    "isp": conn.get("isp") or d.get("isp") or "N/A",
                    "country": d.get("country") or "N/A",
                    "city": d.get("city") or "N/A",
                }
    except Exception:
        pass
    return {"ip": ip_addr}


def resolve_hosting_with_ai(host, evidence_bundle):
    from vlsg import AI_MODEL, fmt_text

    if not os.environ.get("GEMINI_API_KEY"):
        return None, "GEMINI_API_KEY environment variable not set."

    client = genai.Client()
    prompt = (
        f"Domain: {host}\n"
        "You are analyzing 5 hosting/infrastructure detection signals for this domain:\n"
        "1) HTTP response headers\n"
        "2) IP & ASN/ISP/Org details\n"
        "3) DNS records (A, AAAA, NS, CNAME)\n"
        "4) SSL certificate issuer/SAN\n"
        "5) HTML/platform hints\n\n"
        "Determine the most likely hosting provider, cloud/PaaS platform, or CDN/edge "
        "infrastructure. If multiple providers appear (e.g. CDN in front of origin/host), "
        "state the primary/detected hosting clearly and concisely in plain text. "
        "Do not write '(Detected by AI)' yourself; plain text only.\n\n"
        f"{json.dumps(evidence_bundle, ensure_ascii=False)}"
    )

    interaction = client.interactions.create(
        model=AI_MODEL,
        input=prompt,
    )
    return fmt_text((interaction.output_text or "").strip()), None


def run_host_detection(raw_target):
    from vlsg import (
        decode,
        extract_host,
        fetch,
        make_progress,
        normalize_url,
        read_limited,
    )
    from check.chk_ssl import fetch_ssl_tls_bundle

    host = extract_host(raw_target)
    if not host:
        return None, "[!] Invalid domain."

    bar = make_progress()
    url = normalize_url(raw_target) or f"https://{host}"
    html_snippet = ""
    header_hints = {}
    interesting_keys = [
        "server",
        "via",
        "x-powered-by",
        "cf-ray",
        "cf-cache-status",
        "x-vercel-id",
        "x-vercel-cache",
        "x-nf-request-id",
        "x-amz-cf-id",
        "x-amz-cf-pop",
        "x-github-request-id",
        "x-served-by",
        "x-cache",
        "alt-svc",
        "nel",
        "report-to",
    ]

    bar.update(15, "Probing HTTP headers...")
    try:
        resp = fetch(url, method="GET", allow_redirects=True, timeout=20)
        lower_h = {k.lower(): v for k, v in resp.headers.items()}
        for k in interesting_keys:
            if k in lower_h:
                header_hints[k] = lower_h[k]
        ctype = resp.headers.get("Content-Type", "")
        body = read_limited(resp)
        html_snippet = decode(body, ctype)[:4000]
    except Exception:
        pass

    bar.update(35, "Resolving DNS records...")
    dns_info = get_dns_clues(host)
    primary_ip = (
        dns_info["a"][0]
        if dns_info.get("a")
        else (dns_info["aaaa"][0] if dns_info.get("aaaa") else None)
    )

    bar.update(55, "Inspecting SSL certificate...")
    ssl_info = {}
    try:
        ssl_info = fetch_ssl_tls_bundle(host, port=443, timeout=10)
        if not primary_ip and ssl_info.get("ip"):
            primary_ip = ssl_info["ip"]
    except Exception:
        pass

    bar.update(70, "Checking IP & ASN...")
    asn_info = get_ip_asn_info(primary_ip)

    heuristic_candidates = []
    server_val = header_hints.get("server", "").lower()
    org_val = f"{asn_info.get('org', '')} {asn_info.get('isp', '')}".lower()
    ns_str = " ".join(dns_info.get("ns", [])).lower()
    cname_str = " ".join(dns_info.get("cname", [])).lower()
    issuer_val = str(ssl_info.get("issuer_o", "")).lower()
    html_low = html_snippet.lower()

    if (
        "cloudflare" in server_val
        or "cf-ray" in header_hints
        or "cloudflare" in org_val
        or "cloudflare" in ns_str
    ):
        heuristic_candidates.append("Cloudflare")
    if "vercel" in server_val or "x-vercel-id" in header_hints or "vercel" in cname_str:
        heuristic_candidates.append("Vercel")
    if "netlify" in server_val or "x-nf-request-id" in header_hints or "netlify" in cname_str:
        heuristic_candidates.append("Netlify")
    if (
        "github.com" in server_val
        or "x-github-request-id" in header_hints
        or "github.io" in cname_str
    ):
        heuristic_candidates.append("GitHub Pages / GitHub")
    if (
        "amazon" in org_val
        or "aws" in org_val
        or "x-amz-cf-id" in header_hints
        or "amazonaws.com" in cname_str
    ):
        heuristic_candidates.append("Amazon Web Services (AWS)")
    if (
        "google" in org_val
        or "googleusercontent" in org_val
        or "google trust services" in issuer_val
    ):
        heuristic_candidates.append("Google Cloud")
    if "digitalocean" in org_val:
        heuristic_candidates.append("DigitalOcean")
    if "hetzner" in org_val:
        heuristic_candidates.append("Hetzner")
    if "ovh" in org_val:
        heuristic_candidates.append("OVH")
    if "litespeed" in server_val:
        heuristic_candidates.append("LiteSpeed Hosting")
    if "blogger" in html_low or "blogspot.com" in html_low:
        heuristic_candidates.append("Blogger")
    if "shopify" in html_low or "myshopify.com" in cname_str:
        heuristic_candidates.append("Shopify")
    if "pythonanywhere" in org_val or "pythonanywhere" in cname_str:
        heuristic_candidates.append("PythonAnywhere")

    dedup_candidates = []
    for c in heuristic_candidates:
        if c not in dedup_candidates:
            dedup_candidates.append(c)

    evidence = {
        "domain": host,
        "way_1_headers": header_hints,
        "way_2_ip_asn": asn_info,
        "way_3_dns": dns_info,
        "way_4_ssl": {
            "issuer": ssl_info.get("issuer_o", "N/A"),
            "subject_cn": ssl_info.get("subject_cn", "N/A"),
            "san": ssl_info.get("san", []),
        },
        "way_5_html_signals": {
            "has_html": bool(html_snippet),
            "sample_length": len(html_snippet),
        },
        "candidates": dedup_candidates,
    }

    bar.update(85, "Analyzing host signals...")
    ai_text, ai_err = resolve_hosting_with_ai(host, evidence)
    detected_by_ai = False

    if ai_text and not ai_err:
        final_answer = ai_text
        detected_by_ai = True
    elif dedup_candidates:
        final_answer = ", ".join(dedup_candidates)
    else:
        final_answer = asn_info.get("org") or asn_info.get("isp") or "Unknown / Undetermined"
        if ai_err:
            final_answer = f"{final_answer} ({ai_err})"

    bar.done("Host resolved")
    result = {
        "domain": host,
        "hosting": final_answer,
        "detected_by_ai": detected_by_ai,
        "ip": primary_ip or "N/A",
        "asn": asn_info.get("asn", "N/A"),
        "org": asn_info.get("org", "N/A"),
        "server": header_hints.get("server", "N/A"),
        "dns": dns_info,
        "ssl_issuer": ssl_info.get("issuer_o", "N/A"),
        "checked_at": datetime.now().isoformat(timespec="seconds"),
    }
    return result, None


def display_host_result(res):
    from vlsg import C_DIM, p_info, p_ok, p_out

    p_out()
    p_info(f"[HOST] {res['domain']}")
    p_ok(f"  Result: {res['hosting']}")
    p_out(f"  IP: {res['ip']} | Org: {res['org']} | ASN: {res['asn']}")
    p_out(f"  Server: {res['server']} | SSL Issuer: {res['ssl_issuer']}")
    if res.get("detected_by_ai"):
        p_out("  (Detected by AI)", C_DIM)
    p_out()


def run_chk_host(target, state):
    from vlsg import p_warn

    res, err = run_host_detection(target)
    if err:
        p_warn(err)
        return
    state["last_host"] = res
    display_host_result(res)
