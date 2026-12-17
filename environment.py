"""Runtime dependency audit for every recon tool.

Powers the /api/environment endpoint and the 'Environment' section of the UI.
It reports what is actually installed right now, what fallback is used when a
binary is missing, exact install commands, and the process steps each tool
follows.
"""

import os
import platform
import shutil
import sys
from datetime import datetime
from importlib.util import find_spec

WINDOWS = os.name == "nt"

TOOL_ENVIRONMENT = [
    {
        "tool": "ping",
        "name": "Ping",
        "binaries": ["ping"],
        "mode": "binary",
        "requirement": "Python 3.10+, OS ping utility. No pip package.",
        "install_windows": "Built-in: C:\\Windows\\System32\\ping.exe",
        "install_linux": "sudo apt install iputils-ping",
        "fallback": "None — if ping is missing, the tool returns a clear error.",
        "steps": [
            "Validate the target as a domain or IP address",
            "Build 'ping -n 4' on Windows or 'ping -c 4' on Linux",
            "Run with shell=False and a 20-second timeout",
            "Parse Sent / Received / TTL fields",
            "Return latency (ms) and host-up status",
        ],
    },
    {
        "tool": "traceroute",
        "name": "Traceroute",
        "binaries": ["tracert", "traceroute"] if WINDOWS else ["traceroute", "tracert"],
        "mode": "binary",
        "requirement": "OS traceroute utility. No pip package.",
        "install_windows": "Built-in: C:\\Windows\\System32\\tracert.exe",
        "install_linux": "sudo apt install traceroute",
        "fallback": "None — a clear error is returned if the binary is missing.",
        "steps": [
            "Validate the target",
            "Select tracert or traceroute based on the platform",
            "Run with a 30-second timeout and a maximum of 20 hops",
            "Parse numbered hop lines",
            "Return the hop list and raw output",
        ],
    },
    {
        "tool": "whois",
        "name": "WHOIS",
        "binaries": [],
        "mode": "native",
        "requirement": "Python socket (stdlib), outbound TCP port 43.",
        "install_windows": "No install needed — allow outbound TCP port 43.",
        "install_linux": "No install needed — optional: sudo apt install whois",
        "fallback": "If port 43 is blocked, return an error message (other tools are unaffected).",
        "steps": [
            "Accept domains only (IP addresses are rejected)",
            "Query whois.iana.org:43 to find the referral server",
            "Send the real query to the referral WHOIS server",
            "Parse registrar, dates and name servers with regex",
            "Return structured fields and raw text",
        ],
    },
    {
        "tool": "dns",
        "name": "DNS Lookup",
        "binaries": ["dig"],
        "mode": "native",
        "requirement": "Python socket (stdlib). dig is an optional enhancement.",
        "install_windows": "Optional dig: https://www.isc.org/download/",
        "install_linux": "sudo apt install dnsutils  (dig optional)",
        "fallback": "If dig is unavailable, the Python resolver still works — no feature loss.",
        "steps": [
            "Validate the hostname",
            "Get A records and aliases with gethostbyname_ex",
            "Get AAAA records with getaddrinfo(AF_INET6)",
            "Append dig output when dig is available",
            "Return records and a raw dump",
        ],
    },
    {
        "tool": "crtsh",
        "name": "crt.sh Subdomains",
        "binaries": [],
        "mode": "native",
        "requirement": "requests + internet access (crt.sh API).",
        "install_windows": "pip install requests",
        "install_linux": "pip3 install requests",
        "fallback": "If the API is slow or unavailable, the tool returns an error.",
        "steps": [
            "Validate the domain",
            "GET https://crt.sh/?q=%25.domain&output=json",
            "Split the name_value field (newline separated)",
            "Remove wildcard prefixes, deduplicate and cap at 200",
            "Return the subdomain list",
        ],
    },
    {
        "tool": "subfinder",
        "name": "Subdomain Enum",
        "binaries": ["subfinder"],
        "mode": "binary",
        "requirement": "subfinder binary (optional). Fallback: crt.sh.",
        "install_windows": "Download subfinder.exe from GitHub Releases and add it to PATH.",
        "install_linux": "go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest",
        "fallback": "subfinder missing → crt.sh certificate transparency fallback (currently active).",
        "steps": [
            "Validate the domain",
            "If subfinder is found, run 'subfinder -d <target> -silent'",
            "Otherwise call the crt.sh fallback",
            "Deduplicate, lowercase and cap the results",
            "Return the final subdomain list",
        ],
    },
    {
        "tool": "harvester",
        "name": "theHarvester (OSINT)",
        "binaries": ["theHarvester", "theharvester"],
        "mode": "binary",
        "requirement": "theHarvester (optional). Fallback: DuckDuckGo HTML + crt.sh.",
        "install_windows": "pip install theHarvester  (or clone from GitHub + pip install -r requirements.txt)",
        "install_linux": "pip3 install theHarvester",
        "fallback": "Binary missing → public search + crt.sh for emails/hosts (currently active).",
        "steps": [
            "Validate the domain",
            "If the binary is found, run '-d <target> -b bing'",
            "In fallback mode, send a DuckDuckGo HTML search query",
            "Collect emails by regex and hosts from crt.sh",
            "Return results with their sources",
        ],
    },
    {
        "tool": "nmap",
        "name": "Port Scan",
        "binaries": ["nmap"],
        "mode": "binary",
        "requirement": "nmap (optional). Fallback: fixed allowlist TCP connect scan.",
        "install_windows": "https://nmap.org/download.html  (Nmap setup.exe)",
        "install_linux": "sudo apt install nmap",
        "fallback": "nmap missing → TCP connect scan on 24 common ports (currently active).",
        "steps": [
            "Confirm the authorization checkbox",
            "Validate the target",
            "If nmap is found, run '-sS -p 1-1000 -T4'",
            "Otherwise run a threaded connect scan on the fixed 24-port allowlist",
            "Return open ports and service names",
        ],
    },
    {
        "tool": "headers",
        "name": "HTTP Headers",
        "binaries": [],
        "mode": "native",
        "requirement": "requests. Outbound HTTP/HTTPS.",
        "install_windows": "pip install requests",
        "install_linux": "pip3 install requests",
        "fallback": "If HTTPS fails, retry automatically over HTTP.",
        "steps": [
            "Build an https:// URL from the target",
            "GET with browser-like User-Agent (redirects follow)",
            "Capture the status code and all headers",
            "Check for six security headers",
            "Return headers, the missing list and raw output",
        ],
    },
    {
        "tool": "redhawk",
        "name": "Web Recon (Red Hawk style)",
        "binaries": [],
        "mode": "native",
        "requirement": "requests + socket (stdlib). PHP / RED_HAWK is not required.",
        "install_windows": "No extra install needed (the original RED_HAWK required PHP).",
        "install_linux": "No extra install needed (the original RED_HAWK required php-cli).",
        "fallback": "Each sub-check handles its own errors — one failure does not stop the others.",
        "steps": [
            "Validate the domain",
            "Run headers + DNS + WHOIS + crt.sh subdomains",
            "Fetch /robots.txt and /sitemap.xml",
            "Aggregate all sections into one report",
            "Return structured data and raw text",
        ],
    },
]


def environment_report():
    """Build a live snapshot of installed binaries and packages."""
    packages = {}
    for module in ("flask", "requests", "fpdf", "PIL"):
        packages[module] = bool(find_spec(module))

    tools = []
    for spec in TOOL_ENVIRONMENT:
        path = ""
        binary = ""
        for candidate in spec["binaries"]:
            found = shutil.which(candidate)
            if found:
                binary = candidate
                path = found
                break

        if spec["mode"] == "binary":
            status = "ready" if path else "fallback"
        else:
            status = "ready"

        tools.append(
            {
                "tool": spec["tool"],
                "name": spec["name"],
                "status": status,
                "mode": spec["mode"],
                "binary": binary,
                "path": path,
                "missing": [] if path else list(spec["binaries"]),
                "requirement": spec["requirement"],
                "install_windows": spec["install_windows"],
                "install_linux": spec["install_linux"],
                "fallback": spec["fallback"],
                "steps": spec["steps"],
            }
        )

    ready = sum(1 for t in tools if t["status"] == "ready")
    return {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "packages": packages,
        "tools": tools,
        "summary": {
            "total": len(tools),
            "ready": ready,
            "fallback": len(tools) - ready,
        },
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }
