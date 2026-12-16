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
        "fallback": "None — agar ping missing hai to tool error report karta hai.",
        "steps": [
            "Target ko domain/IP ke taur par validate karna",
            "Windows par 'ping -n 4', Linux par 'ping -c 4' banana",
            "shell=False ke saath 20s timeout mein chalana",
            "Sent / Received / TTL parse karna",
            "Latency (ms) aur host-up status return karna",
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
        "fallback": "None — missing binary par clear error.",
        "steps": [
            "Target validate karna",
            "Platform ke hisaab se tracert / traceroute select karna",
            "Max 20 hops ke saath 30s timeout mein chalana",
            "Numbered hop lines parse karna",
            "Hop list aur raw output return karna",
        ],
    },
    {
        "tool": "whois",
        "name": "WHOIS",
        "binaries": [],
        "mode": "native",
        "requirement": "Python socket (stdlib), outbound TCP port 43.",
        "install_windows": "Koi install nahi — port 43 outbound allow hona chahiye.",
        "install_linux": "Koi install nahi — optional: sudo apt install whois",
        "fallback": "Port 43 block ho to error message (doosra tool affect nahi hota).",
        "steps": [
            "Sirf domain accept karna (IP reject)",
            "whois.iana.org:43 par query karke referral server dhundna",
            "Referral whois server par asli query bhejna",
            "Registrar / dates / name servers regex se parse karna",
            "Structured fields + raw text return karna",
        ],
    },
    {
        "tool": "dns",
        "name": "DNS Lookup",
        "binaries": ["dig"],
        "mode": "native",
        "requirement": "Python socket (stdlib). dig optional enhancement hai.",
        "install_windows": "Optional dig: https://www.isc.org/download/",
        "install_linux": "sudo apt install dnsutils  (dig optional)",
        "fallback": "dig na ho to Python resolver hi kaam karta hai — koi feature loss nahi.",
        "steps": [
            "Hostname validate karna",
            "gethostbyname_ex se A records aur aliases lena",
            "getaddrinfo(AF_INET6) se AAAA records lena",
            "Agar dig available ho to uska output append karna",
            "Records + raw dump return karna",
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
        "fallback": "API slow/down ho to tool error return karta hai.",
        "steps": [
            "Domain validate karna",
            "GET https://crt.sh/?q=%25.domain&output=json",
            "name_value field split karna (newline separated)",
            "Wildcard prefix hatana, dedupe karna, 200 cap",
            "Subdomain list return karna",
        ],
    },
    {
        "tool": "subfinder",
        "name": "Subdomain Enum",
        "binaries": ["subfinder"],
        "mode": "binary",
        "requirement": "subfinder binary (optional). Fallback: crt.sh.",
        "install_windows": "GitHub Releases se subfinder.exe download karke PATH mein daalein.",
        "install_linux": "go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest",
        "fallback": "subfinder missing → crt.sh certificate transparency fallback (yehi ab chal raha hai).",
        "steps": [
            "Domain validate karna",
            "Agar subfinder mile to 'subfinder -d <target> -silent' chalana",
            "Na mile to crt.sh fallback call karna",
            "Dedupe + lowercase + cap",
            "Final subdomain list return karna",
        ],
    },
    {
        "tool": "harvester",
        "name": "theHarvester (OSINT)",
        "binaries": ["theHarvester", "theharvester"],
        "mode": "binary",
        "requirement": "theHarvester (optional). Fallback: DuckDuckGo HTML + crt.sh.",
        "install_windows": "pip install theHarvester  (ya GitHub se clone + pip install -r requirements.txt)",
        "install_linux": "pip3 install theHarvester",
        "fallback": "Binary missing → public search + crt.sh se emails/hosts (ab yahi chal raha hai).",
        "steps": [
            "Domain validate karna",
            "Agar binary mile to '-d <target> -b bing' chalana",
            "Fallback me DuckDuckGo HTML search query bhejna",
            "Email regex + crt.sh hosts gather karna",
            "Sources ke saath results return karna",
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
        "fallback": "nmap missing → 24 common ports par TCP connect scan (ab yahi chal raha hai).",
        "steps": [
            "Authorization checkbox confirm karna",
            "Target validate karna",
            "Agar nmap mile to '-sS -p 1-1000 -T4' chalana",
            "Warna fixed 24-port allowlist par threaded connect scan",
            "Open ports + service names return karna",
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
        "fallback": "https fail ho to automatically http par retry.",
        "steps": [
            "Target se https:// URL banana",
            "GET with browser-like User-Agent (redirects follow)",
            "Status code aur saare headers capture karna",
            "6 security headers ki presence check karna",
            "Headers + missing list + raw return karna",
        ],
    },
    {
        "tool": "redhawk",
        "name": "Web Recon (Red Hawk style)",
        "binaries": [],
        "mode": "native",
        "requirement": "requests + socket (stdlib). PHP / RED_HAWK zaroori nahi.",
        "install_windows": "Koi extra install nahi (original RED_HAWK ke liye PHP chahiye tha).",
        "install_linux": "Koi extra install nahi (original RED_HAWK ke liye php-cli chahiye tha).",
        "fallback": "Har sub-check apna error handle karta hai — ek fail ho to baaki chalte hain.",
        "steps": [
            "Domain validate karna",
            "Headers + DNS + WHOIS + crt.sh subdomains chalana",
            "/robots.txt aur /sitemap.xml fetch karna",
            "Sab sections ko ek report me aggregate karna",
            "Structured data + raw text return karna",
        ],
    },
]


def environment_report():
    """Build a live snapshot of installed binaries and packages."""
    packages = {}
    for module in ("flask", "requests", "PIL"):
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
