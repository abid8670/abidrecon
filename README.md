<div align="center">

<img src="static/logo.webp" alt="AbidRecon logo" width="180">

# AbidRecon — Flask Web Reconnaissance Console

</div>

A professional, browser-based OSINT / reconnaissance workspace with ten classic
information-gathering tools. Type a domain, pick a tool, and get clean parsed results
with a live dependency audit.

**Built by [Abid Iqbal](https://github.com/abid8670)** — Assistant Manager IT & Networks at
Blue Group of Companies (Khilafat Cola), IT Manager / Digital Transformation Consultant and
cyber security practitioner from Lahore, Pakistan. 6+ years across infrastructure, ERP/HRMS
and workflow automation; creator of **Zenora** and **AbidRecon**.
SkillFront **ISO/IEC 27001 Information Security Associate™**
([verifiable badge](https://www.skillfront.com/Badges/57568027990934), certificate no. 57568027990934, issued 2026-11-11, lifetime validity).

> ⚠️ **Authorized testing only.** Active tools (ping, traceroute, port scan)
> require an explicit permission checkbox. Never point this at systems you do
> not own or have written permission to test.

## Features

- **10 recon tools** — passive OSINT and active network checks in one UI.
- **Live dependency audit** at `/api/environment` — shows the real binary path, requirement,
  Windows/Linux install commands, fallback engine and numbered process steps for every tool.
- **Deep tool details** — expand "Setup & steps" on any tool card, or read the full
  Environment section for the complete matrix.
- **Safe by design** — fixed tool registry, validated targets, `shell=False`, timeouts,
  authorization gate, `textContent` rendering, escaped reports, localhost binding.
- **Clean output** — parsed JSON and raw text tabs, copy buttons, filters and a
  standalone downloadable HTML report.

## Commands implemented

| Tool | Original command | Implementation |
|---|---|---|
| Ping | `ping -c 4` | `ping` binary (platform-aware) + latency parsing |
| Traceroute | `traceroute` | `tracert`/`traceroute` binary + hop parsing |
| WHOIS | `whois example.com` | Native port-43 WHOIS (no binary needed) |
| DNS | `dig example.com A +short` | Python `socket` resolver, `dig` used if present |
| crt.sh | `curl .../output=json \| jq ...` | `requests` + certificate transparency parsing |
| theHarvester | `theHarvester -d ... -b bing` | Binary if present, else OSINT fallback (DuckDuckGo + crt.sh) |
| Subfinder | `subfinder -d ... -silent` | Binary if present, else crt.sh fallback |
| Nmap | `nmap -sS -p 1-1000 -T4` | `nmap` if present, else TCP-connect fallback on fixed port allowlist |
| HTTP headers | `curl -I` | `requests` GET + missing security header detection |
| Red Hawk | `php rhawk.php -i` | Aggregated: headers + DNS + WHOIS + subdomains + robots/sitemap |

## Dependency audit matrix

Audit is performed live by `environment.py` when the page loads and on "Re-run audit".
The table below is a snapshot from the development machine (Windows, Python 3.13.7).

| Tool | Needed | Status on dev machine | Where to install | If missing |
|---|---|---|---|---|
| Ping | OS `ping` | ✅ `C:\Windows\System32\ping.EXE` | Built-in on Windows · Linux: `sudo apt install iputils-ping` | Clear error |
| Traceroute | `tracert` / `traceroute` | ✅ `tracert.exe` (built-in) | Built-in on Windows · Linux: `sudo apt install traceroute` | Clear error |
| WHOIS | Python socket + port 43 | ✅ Native, no binary | No install; allow outbound TCP 43 · optional `whois` package | Network error only |
| DNS | Python socket (`dig` optional) | ✅ Native (`dig` missing, not required) | Linux: `sudo apt install dnsutils` · Windows: ISC BIND download | Python resolver still works |
| crt.sh | `requests` + internet | ✅ `requests` installed | `pip install requests` | API error returned |
| Subfinder | `subfinder` (optional) | ⚠️ Missing → **crt.sh fallback** | GitHub Releases (`.exe` on PATH) · Linux: `go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest` | Certificate-transparency fallback |
| theHarvester | `theHarvester` (optional) | ⚠️ Missing → **OSINT fallback** | `pip install theHarvester` | DuckDuckGo + crt.sh fallback |
| Nmap | `nmap` (optional) | ⚠️ Missing → **TCP connect fallback** | https://nmap.org/download.html · Linux: `sudo apt install nmap` | 24 common ports via socket scan |
| HTTP headers | `requests` | ✅ `requests` installed | `pip install requests` | HTTPS → HTTP retry |
| Red Hawk | None extra (PHP not required) | ✅ Native aggregate | Original RED_HAWK needs PHP; this UI does not | Per-section error isolation |

Python packages checked: **Flask ✅, requests ✅, Pillow ✅** (Pillow only used for image inspection during development).
Binaries found: `ping`, `tracert`, `curl`. Missing: `traceroute`, `nmap`, `dig`, `whois`,
`subfinder`, `theHarvester`, `jq`, `php` — none of these block the app because every
missing binary has either a Python-native implementation or a documented fallback.

## Install & run

```bash
cd recon_web
python -m pip install -r requirements.txt
python -m recon_web.app
# open http://127.0.0.1:5000
```

Optional extras (only needed if you want the real binaries instead of fallbacks):

```bash
python -m pip install theHarvester
# nmap:  https://nmap.org/download.html
# subfinder: go install github.com/projectdiscovery/subfinder/v2/cmd/subfinder@latest
# dig (Linux): sudo apt install dnsutils
```

Bind address and timeouts can be changed with env vars:
`RECON_HOST`, `RECON_PORT`, `RECON_REQUEST_TIMEOUT`, `RECON_COMMAND_TIMEOUT`,
`RECON_MAX_SUBDOMAINS`, `RECON_SCAN_THREADS`.

## Safety design

- Target is validated to a **bare domain or IP** — URLs, paths and shell
  characters are rejected before anything runs.
- Every subprocess uses an **argument list with `shell=False`** and a timeout.
- Tool ids are a **fixed registry**; the browser never sends a command string.
- **Active tools are gated** behind an authorization checkbox.
- Output is rendered with `textContent` in JS and escaped in reports.
- The server binds to **127.0.0.1** by default.

## API

| Endpoint | Method | Purpose |
|---|---|---|
| `/` | GET | Web UI |
| `/api/tools` | GET | Tool metadata |
| `/api/environment` | GET | Live dependency audit (binaries, packages, requirements, steps) |
| `/health` | GET | Health check |
| `/robots.txt` | GET | Crawler instructions and sitemap reference |
| `/sitemap.xml` | GET | Sitemap for search engines |
| `/api/scan` | POST | `{tool, target, authorized}` → `ToolResult` JSON |
| `/api/report` | POST | `{results, target}` → standalone HTML report |

## Tests

```bash
# from the workspace root
python -m unittest discover -s recon_web/tests -t . -v
```

## About the maker

**Abid Iqbal** ([@abid8670](https://github.com/abid8670)) — Assistant Manager IT & Networks at
**Blue Group of Companies (Khilafat Cola)** since Oct 2025; IT Manager, Digital Transformation
Consultant and cyber security practitioner based in **Lahore, Pakistan**. 6+ years spanning
digital transformation, infrastructure management, ERP/HRMS platforms (SAP Business One, Laravel,
Zenora) and n8n workflow automation.

Earlier roles: Assistant Manager IT at **Blue Properties.com** (Apr 2023 – Sep 2025), IT Executive
at **Next Pharmaceutical Product Pvt. Limited** (Dec 2021 – Apr 2023) and IT Officer at
**AZO Tech** (Aug 2019 – Oct 2021).

**Education & certifications:** BSIT, Global Institute, Lahore (Oct 2015 – Sep 2019); Cyber Security
Specialist Training, ITU Lahore (Mar 2019 – Aug 2019; Kali Linux, Nmap, Wireshark, Metasploit,
Burp Suite, OWASP ZAP); CCNA training, Peak Solution College, Lahore (Jul 2015); and the SkillFront
**ISO/IEC 27001 Information Security Associate™** credential — certificate #57568027990934,
issued 2026-11-11, lifetime validity ([verify badge](https://www.skillfront.com/Badges/57568027990934)).

Contact: [email](mailto:Abid8670@gmail.com) · [phone / WhatsApp](https://wa.me/923014671929) (+92 301 4671929) ·
[GitHub](https://github.com/abid8670)

## Search visibility (SEO)

The landing page ships with descriptive `<title>`, meta description and keywords, Open Graph and
Twitter cards, a canonical link to the repository, semantic headings, image alt text and JSON-LD
structured data describing both **Abid Iqbal** (Person) and **AbidRecon** (SoftwareApplication).
`/robots.txt` and `/sitemap.xml` are available for crawlers. Names used for indexing:
“AbidRecon”, “Abid Iqbal” and “abid8670”.

## Credits

- **Application, design and code:** Abid Iqbal — https://github.com/abid8670
- **Certification:** ISO/IEC 27001 Information Security Associate™, SkillFront — https://www.skillfront.com/Badges/57568027990934

Educational use only. Authorized testing only.
