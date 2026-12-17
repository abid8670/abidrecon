"""Reconnaissance tools used by the web UI.

Safety rules enforced here:
- only the fixed functions below can run, no arbitrary shell strings
- every target passes through utils.validate_target() in the route layer
- subprocess calls use argument lists with shell=False and timeouts
- active tools are gated behind an explicit permission checkbox in the UI
"""

import json
import os
import re
import shutil
import socket
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass, field
from datetime import datetime
from functools import wraps

import requests
import urllib3

try:  # package import (tests, `python -m recon_web.app`)
    from .utils import http_url, is_ip, run_command, truncate, whois_query
except ImportError:  # repo-root import (Vercel `api/index.py`)
    from utils import http_url, is_ip, run_command, truncate, whois_query

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

SECURITY_HEADERS = [
    "Content-Security-Policy",
    "Strict-Transport-Security",
    "X-Frame-Options",
    "X-Content-Type-Options",
    "Referrer-Policy",
    "Permissions-Policy",
]

COMMON_PORTS = {
    21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp", 53: "dns",
    80: "http", 110: "pop3", 135: "msrpc", 139: "netbios", 143: "imap",
    443: "https", 445: "smb", 465: "smtps", 587: "submission",
    993: "imaps", 995: "pop3s", 1433: "mssql", 1521: "oracle",
    3306: "mysql", 3389: "rdp", 5432: "postgres", 5900: "vnc",
    6379: "redis", 8080: "http-alt", 8443: "https-alt",
}


@dataclass
class ToolResult:
    tool: str
    title: str
    target: str
    category: str
    status: str = "ok"
    engine: str = "native"
    command: str = ""
    summary: str = ""
    data: dict = field(default_factory=dict)
    raw: str = ""
    error: str = ""
    duration: float = 0.0
    timestamp: str = ""

    def to_dict(self):
        return asdict(self)


def timed(fn):
    """Attach duration and timestamp to every ToolResult."""

    @wraps(fn)
    def wrapper(target, settings):
        started = time.monotonic()
        result = fn(target, settings)
        result.duration = round(time.monotonic() - started, 2)
        result.timestamp = datetime.now().isoformat(timespec="seconds")
        return result

    return wrapper


def _result(tool, title, target, category, **kwargs):
    return ToolResult(tool=tool, title=title, target=target, category=category, **kwargs)


def _field(pattern, text, default="—"):
    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    return match.group(1).strip() if match else default


# ---------------------------------------------------------------- ping
@timed
def tool_ping(target, settings):
    args = (
        ["ping", "-n", "4", target]
        if os.name == "nt"
        else ["ping", "-c", "4", target]
    )
    code, out, err, missing = run_command(args, settings.command_timeout)
    if missing:
        return _result("ping", "Ping", target, "active", status="error", engine="binary",
                       error="ping binary is not available.", command=" ".join(args))
    if code is None:
        return _result("ping", "Ping", target, "active", status="error", engine="binary",
                       error=err, command=" ".join(args))

    sent = _field(r"(?:Packets: Sent = |)(\d+) packets", out, "—")
    received = _field(r"Received = (\d+)|(\d+) received", out, "—")
    times = [float(t) for t in re.findall(r"time[=<]\s*(\d+(?:\.\d+)?)\s*ms", out)]
    avg = round(sum(times) / len(times), 2) if times else None

    data = {
        "sent": sent,
        "received": received if received != "—" else "—",
        "avg_latency_ms": avg,
        "host_up": bool(times) or "TTL=" in out or "ttl=" in out,
    }
    return _result("ping", "Ping", target, "active", engine="binary", command=" ".join(args),
                   data=data, raw=truncate(out + err),
                   summary=f"host_up={data['host_up']}" + (f" · avg={avg} ms" if avg else ""))


# ---------------------------------------------------------- traceroute
@timed
def tool_traceroute(target, settings):
    args = (
        ["tracert", "-d", "-h", "20", target]
        if os.name == "nt"
        else ["traceroute", "-n", "-m", "20", target]
    )
    code, out, err, missing = run_command(args, settings.command_timeout)
    if missing:
        return _result("traceroute", "Traceroute", target, "active", status="error", engine="binary",
                       error="tracert/traceroute is not installed.", command=" ".join(args))
    if code is None:
        return _result("traceroute", "Traceroute", target, "active", status="error", engine="binary",
                       error=err, command=" ".join(args))

    hops = []
    for line in out.splitlines():
        stripped = line.strip()
        if re.match(r"^\d+\s", stripped):
            hops.append(stripped[:160])
    data = {"hop_count": len(hops), "hops": hops[:25]}
    return _result("traceroute", "Traceroute", target, "active", engine="binary",
                   command=" ".join(args), data=data, raw=truncate(out + err),
                   summary=f"{len(hops)} hops traced")


# ---------------------------------------------------------------- whois
@timed
def tool_whois(target, settings):
    if is_ip(target):
        return _result("whois", "WHOIS", target, "passive", status="error",
                       error="WHOIS is for domains, not IP addresses.")
    try:
        iana = whois_query("whois.iana.org", target, settings.request_timeout)
        referral = re.search(r"(?im)^whois:\s*(\S+)", iana)
        server = referral.group(1) if referral else "whois.verisign-grs.com"
        raw = whois_query(server, target, settings.request_timeout)
    except Exception as exc:
        return _result("whois", "WHOIS", target, "passive", status="error",
                       error=f"WHOIS query fail: {exc}")

    fields = {
        "registrar": _field(r"^Registrar:\s*(.+)$", raw),
        "created": _field(r"^(?:Creation Date|created|Registered on):\s*(.+)$", raw),
        "expires": _field(r"^(?:Registry Expiry Date|Expiry Date|paid-till):\s*(.+)$", raw),
        "country": _field(r"^(?:Registrant Country|Country):\s*(.+)$", raw),
        "organization": _field(r"^Registrant Organization:\s*(.+)$", raw),
        "name_servers": sorted(set(re.findall(r"(?im)^Name Server:\s*(\S+)", raw))),
        "status": sorted(set(re.findall(r"(?im)^Status:\s*(\S+)", raw))),
    }
    return _result("whois", "WHOIS", target, "passive", data=fields, raw=truncate(raw),
                   command=f"whois (port 43) → {server}",
                   summary=f"registrar={fields['registrar']}")


# ------------------------------------------------------------------ DNS
@timed
def tool_dns(target, settings):
    try:
        name, aliases, ipv4 = socket.gethostbyname_ex(target)
        try:
            infos = socket.getaddrinfo(target, None, socket.AF_INET6)
            ipv6 = sorted({info[4][0] for info in infos})
        except socket.gaierror:
            # No AAAA records is normal — keep the A records instead of failing.
            ipv6 = []
        data = {
            "hostname": name,
            "aliases": aliases,
            "a_records": sorted(set(ipv4)),
            "aaaa_records": ipv6,
        }
        raw = "A records:\n" + "\n".join(data["a_records"]) + \
              "\nAAAA records:\n" + ("\n".join(ipv6) or "(none)")
    except socket.gaierror as exc:
        return _result("dns", "DNS Lookup", target, "passive", status="error",
                       error=f"DNS resolve fail: {exc}")

    dig = shutil.which("dig")
    command = f"dig {target} A +short"
    if dig:
        code, out, err, _ = run_command([dig, target, "A", "+short"], settings.command_timeout)
        if code == 0 and out.strip():
            raw += "\n\ndig output:\n" + out.strip()
    return _result("dns", "DNS Lookup", target, "passive", data=data, raw=truncate(raw),
                   command=command,
                   summary=f"{len(data['a_records'])} A · {len(data['aaaa_records'])} AAAA")


# -------------------------------------------------------------- crt.sh
def _crtsh_subdomains(target, settings):
    response = requests.get(
        "https://crt.sh/",
        params={"q": f"%.{target}", "output": "json"},
        headers={"User-Agent": "AbidRecon/1.0"},
        timeout=settings.request_timeout,
        verify=False,
    )
    response.raise_for_status()
    names = set()
    for entry in response.json():
        for line in str(entry.get("name_value", "")).splitlines():
            name = line.strip().lower().lstrip("*.")
            if name.endswith(target) and len(name) < 253:
                names.add(name)
    return sorted(names)[: settings.max_subdomains]


@timed
def tool_crtsh(target, settings):
    if is_ip(target):
        return _result("crt.sh", "crt.sh Subdomains", target, "passive",
                       status="error", error="crt.sh works with domains only.")
    try:
        subs = _crtsh_subdomains(target, settings)
    except Exception as exc:
        return _result("crt.sh", "crt.sh Subdomains", target, "passive",
                       status="error", error=f"crt.sh request fail: {exc}")
    data = {"count": len(subs), "subdomains": subs}
    return _result("crt.sh", "crt.sh Subdomains", target, "passive", data=data,
                   raw="\n".join(subs),
                   command=f"curl -s 'https://crt.sh/?q=%25.{target}&output=json' | jq '.[].name_value' | sort -u",
                   summary=f"{len(subs)} subdomains")


# ------------------------------------------------------------ subfinder
@timed
def tool_subfinder(target, settings):
    if is_ip(target):
        return _result("subfinder", "Subdomain Enum", target, "passive",
                       status="error", error="Subdomain enumeration requires a domain.")
    binary = shutil.which("subfinder")
    command = f"subfinder -d {target} -silent"
    if binary:
        code, out, err, _ = run_command([binary, "-d", target, "-silent"], settings.command_timeout)
        if code == 0 and out.strip():
            subs = sorted({line.strip().lower() for line in out.splitlines() if line.strip()})
            return _result("subfinder", "Subdomain Enum", target, "passive", engine="binary",
                           command=command, data={"count": len(subs), "subdomains": subs},
                           raw=out, summary=f"{len(subs)} subdomains (subfinder)")
        err_note = err.strip()
    else:
        err_note = "subfinder is not installed — using the crt.sh fallback."

    try:
        subs = _crtsh_subdomains(target, settings)
    except Exception as exc:
        return _result("subfinder", "Subdomain Enum", target, "passive", status="error",
                       error=f"{err_note} Fallback also failed: {exc}", command=command)
    return _result("subfinder", "Subdomain Enum", target, "passive", engine="fallback",
                   command=command, data={"count": len(subs), "subdomains": subs},
                   raw="\n".join(subs), summary=f"{len(subs)} subdomains (crt.sh fallback)")


# ----------------------------------------------------------- harvester
@timed
def tool_harvester(target, settings):
    if is_ip(target):
        return _result("harvester", "theHarvester (OSINT)", target, "passive",
                       status="error", error="Email harvesting requires a domain.")

    emails, sources = set(), []
    binary = shutil.which("theHarvester")
    command = f"theHarvester -d {target} -b bing"

    if binary:
        code, out, err, _ = run_command([binary, "-d", target, "-b", "bing"], settings.command_timeout)
        if code == 0:
            emails.update(re.findall(r"[\w.+-]+@" + re.escape(target), out, re.IGNORECASE))
            sources.append("theHarvester (bing)")
        raw_binary = out + err
    else:
        raw_binary = "theHarvester is not installed — using the public OSINT fallback.\n"

    # Fallback: public search result pages + certificate transparency hosts.
    try:
        page = requests.get(
            "https://html.duckduckgo.com/html/",
            params={"q": f"@{target}"},
            headers={"User-Agent": "Mozilla/5.0 (compatible; AbidRecon/1.0)"},
            timeout=settings.request_timeout,
        )
        if page.status_code == 200:
            emails.update(re.findall(r"[\w.+-]+@" + re.escape(target), page.text, re.IGNORECASE))
            sources.append("DuckDuckGo HTML")
    except Exception:
        pass

    try:
        hosts = _crtsh_subdomains(target, settings)
        sources.append("crt.sh")
    except Exception:
        hosts = []

    emails = sorted(emails)[:100]
    data = {"emails": emails, "hosts": hosts, "sources": sources}
    raw = raw_binary + "\nEmails:\n" + ("\n".join(emails) or "(none)") + \
          "\n\nHosts:\n" + ("\n".join(hosts) or "(none)")
    return _result("harvester", "theHarvester (OSINT)", target, "passive",
                   engine="binary" if binary else "fallback", command=command,
                   data=data, raw=truncate(raw),
                   summary=f"{len(emails)} emails · {len(hosts)} hosts")


# ---------------------------------------------------------------- nmap
@timed
def tool_nmap(target, settings):
    binary = shutil.which("nmap")
    command = f"nmap -sS -p 1-1000 -T4 {target}"
    if binary:
        code, out, err, _ = run_command(
            [binary, "-sS", "-p", "1-1000", "-T4", target], settings.command_timeout * 2
        )
        if code == 0:
            ports = re.findall(r"^(\d+)/tcp\s+open\s+(\S+)", out, re.MULTILINE)
            data = {"open_ports": [{"port": int(p), "service": s} for p, s in ports]}
            return _result("nmap", "Port Scan (Nmap)", target, "active", engine="binary",
                           command=command, data=data, raw=truncate(out + err),
                           summary=f"{len(ports)} open ports (nmap)")
        err_note = err.strip() or "nmap exited with an error"
    else:
        err_note = "nmap is not installed — using the TCP connect fallback."

    # Safe fallback: TCP connect to a fixed port allowlist, never arbitrary ports.
    open_ports = []

    def probe(port):
        try:
            with socket.create_connection((target, port), timeout=0.7):
                return {"port": port, "service": COMMON_PORTS.get(port, "unknown")}
        except OSError:
            return None

    with ThreadPoolExecutor(max_workers=settings.scan_threads) as pool:
        futures = [pool.submit(probe, p) for p in COMMON_PORTS]
        for future in as_completed(futures):
            found = future.result()
            if found:
                open_ports.append(found)

    open_ports.sort(key=lambda item: item["port"])
    data = {"open_ports": open_ports}
    raw = err_note + "\n\nOpen ports:\n" + "\n".join(
        f"{item['port']}/tcp  {item['service']}" for item in open_ports
    ) or "(none)"
    return _result("nmap", "Port Scan (Nmap)", target, "active", engine="fallback",
                   command="python tcp-connect fallback (fixed port allowlist)",
                   data=data, raw=truncate(raw),
                   summary=f"{len(open_ports)} open ports (connect fallback)")


# --------------------------------------------------------- HTTP headers
@timed
def tool_headers(target, settings):
    last_error = None
    for scheme in ("https", "http"):
        try:
            response = requests.get(
                http_url(target, scheme),
                timeout=settings.request_timeout,
                verify=False,
                allow_redirects=True,
                headers={"User-Agent": "Mozilla/5.0 (compatible; AbidRecon/1.0)"},
            )
        except requests.RequestException as exc:
            last_error = exc
            continue

        present = {k.lower() for k in response.headers}
        missing = [h for h in SECURITY_HEADERS if h.lower() not in present]
        data = {
            "status_code": response.status_code,
            "final_url": response.url,
            "server": response.headers.get("Server", "—"),
            "content_type": response.headers.get("Content-Type", "—"),
            "headers": dict(response.headers),
            "missing_security_headers": missing,
        }
        raw = f"HTTP {response.status_code}  {response.url}\n" + "\n".join(
            f"{k}: {v}" for k, v in response.headers.items()
        )
        return _result("headers", "HTTP Headers", target, "passive", engine="requests",
                       command=f"curl -I {response.url}",
                       data=data, raw=truncate(raw),
                       summary=f"HTTP {response.status_code} · {len(missing)} headers missing")
    return _result("headers", "HTTP Headers", target, "passive", status="error",
                   error=f"HTTP request fail: {last_error}")


# ------------------------------------------------------------ Red Hawk
@timed
def tool_redhawk(target, settings):
    """Aggregated web recon — Python-native alternative to RED_HAWK."""
    if is_ip(target):
        return _result("redhawk", "Web Recon (Red Hawk style)", target, "passive",
                       status="error", error="Aggregated web recon requires a domain.")

    parts = {}
    notes = []

    header_result = tool_headers.__wrapped__(target, settings)
    parts["headers"] = header_result.data
    notes.append("headers: " + header_result.summary)

    dns_result = tool_dns.__wrapped__(target, settings)
    parts["dns"] = dns_result.data
    notes.append("dns: " + dns_result.summary)

    whois_result = tool_whois.__wrapped__(target, settings)
    parts["whois"] = whois_result.data if whois_result.status == "ok" else {"error": whois_result.error}
    notes.append("whois: " + (whois_result.summary or whois_result.error))

    subs_result = tool_crtsh.__wrapped__(target, settings)
    parts["subdomains"] = subs_result.data
    notes.append("subdomains: " + (subs_result.summary or subs_result.error))

    extras = {}
    for path in ("/robots.txt", "/sitemap.xml"):
        try:
            resp = requests.get(http_url(target) + path, timeout=settings.request_timeout, verify=False)
            extras[path] = {
                "status": resp.status_code,
                "snippet": truncate(resp.text[:1200], 1200),
            }
        except requests.RequestException as exc:
            extras[path] = {"status": None, "snippet": str(exc)}
    parts["extras"] = extras

    raw = "\n".join(notes) + "\n\nrobots.txt:\n" + extras["/robots.txt"]["snippet"] + \
          "\n\nsitemap.xml:\n" + extras["/sitemap.xml"]["snippet"]
    return _result("redhawk", "Web Recon (Red Hawk style)", target, "passive",
                   engine="aggregate", command="headers + dns + whois + crt.sh + robots/sitemap",
                   data=parts, raw=truncate(raw),
                   summary=f"{len(parts)} sections gathered")


@dataclass
class ToolSpec:
    id: str
    name: str
    icon: str
    category: str  # passive | active
    description: str
    fn: object
    tags: tuple = field(default_factory=tuple)


TOOLS = [
    ToolSpec("ping", "Ping", "📡", "active", "Checks whether a host is online and how fast it replies.",
             tool_ping, ("network", "connectivity")),
    ToolSpec("traceroute", "Traceroute", "🛣️", "active", "Shows the path your connection takes to reach a host.",
             tool_traceroute, ("network", "path")),
    ToolSpec("whois", "WHOIS", "📋", "passive", "Shows who registered a domain, when it expires and its name servers.",
             tool_whois, ("osint", "domain")),
    ToolSpec("dns", "DNS Lookup", "🌐", "passive", "Finds the IPv4 and IPv6 addresses behind a domain name.",
             tool_dns, ("dns", "osint")),
    ToolSpec("crtsh", "crt.sh Subdomains", "🔐", "passive", "Finds subdomains from public SSL/TLS certificate records.",
             tool_crtsh, ("subdomain", "osint")),
    ToolSpec("subfinder", "Subdomain Enum", "🧭", "passive", "Finds subdomains of a domain using public sources.",
             tool_subfinder, ("subdomain", "osint")),
    ToolSpec("harvester", "theHarvester (OSINT)", "📧", "passive", "Collects public email addresses and host names linked to a domain.",
             tool_harvester, ("osint", "emails")),
    ToolSpec("nmap", "Port Scan (Nmap)", "🔍", "active", "Checks which common ports are open on a host (permission required).",
             tool_nmap, ("network", "ports")),
    ToolSpec("headers", "HTTP Headers", "🧾", "passive", "Shows the server's reply headers and any missing security headers.",
             tool_headers, ("web", "fingerprint")),
    ToolSpec("redhawk", "Web Recon (Red Hawk style)", "🦅", "passive", "Runs several passive checks and gathers the results in one place.",
             tool_redhawk, ("web", "aggregate")),
]

TOOLS_BY_ID = {tool.id: tool for tool in TOOLS}


def run_tool(tool_id, target, settings):
    spec = TOOLS_BY_ID[tool_id]
    return spec.fn(target, settings)


def tool_metadata():
    return [
        {
            "id": t.id,
            "name": t.name,
            "icon": t.icon,
            "category": t.category,
            "description": t.description,
            "tags": list(t.tags),
        }
        for t in TOOLS
    ]
