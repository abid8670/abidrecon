<div align="center">

<img src="static/logo.webp" alt="AbidRecon logo" width="280">

# AbidRecon — Flask Web Reconnaissance Console

**OSINT & recon workspace · English UI with Google Translate · inline tool results · HTML + PDF reports · [Live demo](https://abidrecon-ydjv.vercel.app)**

</div>

A clean, simple, browser-based OSINT / reconnaissance workspace with ten classic
information-gathering tools. Open the page, enter a domain or IP you are allowed to
test, click **Run** on a tool card, and read the result right under that card. Download an
HTML or PDF report when you are done. Dependency, install and process details live on a
separate **Setup** page, not on the home page — run `python run.py` and missing Python
packages are installed automatically on first run. A separate **About** page explains the
app and its maker in plain English.

**Live demo:** <https://abidrecon-ydjv.vercel.app> (production deployment on Vercel;
passive tools, reports and the Python fallback engines work online — see
[What works on Vercel](#what-works-on-vercel--platform-limits) for the active-tool limits).

**Built by [Abid Iqbal](https://github.com/abid8670)** — Assistant Manager IT & Networks at
Blue Group of Companies (Khilafat Cola), IT Manager / Digital Transformation Consultant and
cyber security practitioner from Lahore, Pakistan. 7+ years across infrastructure, ERP/HRMS
and workflow automation; creator of **Zenora** and **AbidRecon**.
SkillFront **ISO/IEC 27001 Information Security Associate™**
([verifiable badge](https://www.skillfront.com/Badges/57568027990934), certificate no. 57568027990934, issued 2026-11-11, lifetime validity).

> ⚠️ **Authorized testing only.** Active tools (ping, traceroute, port scan)
> require an explicit permission checkbox. Never point this at systems you do
> not own or have written permission to test.

## Features

- **Simple, user-focused home page** — a short hero, a 4-step "How it works" card, the
  10 tool cards, the console and a compact About section. No install instructions,
  dependency audit or process steps on the home page.
- **10 recon tools with plain-English intros** — passive OSINT and active network checks
  in one UI, with category filters (All / Passive / Active). Every tool card describes what
  the tool does in one simple sentence instead of jargon.
- **Results right under the tool** — running a tool from its card renders the latest parsed
  JSON result inside that same card and scrolls it into view automatically. The console
  keeps the full session history as well.
- **Separate Setup & Dependencies page at `/setup`** — plain-English quick start (clone,
  `python run.py`, open the browser), a Windows "Add python.exe to PATH" hint, requirements,
  live audit summary and one card per tool showing requirement, Windows/Linux install
  commands, "If missing" fallback and numbered process steps. Each tool card links directly
  to its Setup card (`/setup#tool-<id>`). A short Vercel note explains what works in the cloud.
- **About page at `/about`** — what AbidRecon is, how it works in four steps, six things
  you can do with it, who built it (Abid Iqbal's bio, experience and verifiable SkillFront
  ISO/IEC 27001 badge), the safety rules and the simple tech stack. The home page keeps only
  a compact About section that links here.
- **One-command install with auto dependency install** — `python run.py` checks Flask,
  requests and fpdf2; any missing package is installed from `requirements.txt`
  automatically, then the app starts. Optional system binaries are never downloaded —
  native Python paths cover nmap, dig, subfinder, theHarvester and whois, while ping and
  traceroute use the operating system's own built-in tools (or show a clear message if absent).
- **HTML + PDF reports** — download a standalone HTML report (`POST /api/report`) or a
  printable PDF report (`POST /api/report.pdf`, built with `fpdf2`) for the current target
  and session. Both carry the "AbidRecon by Abid Iqbal" attribution.
- **English UI + Google Translate** — all interface text and backend messages are in
  English, with a language selector (English, Urdu, Hindi, Arabic, Spanish, French, German,
  Chinese) powered by the official Google Translate widget.
- **Bigger branding** — the AbidRecon logo is enlarged in the navbar (52 px), hero card
  (150 px), footer (38 px) and this README (280 px).
- **Live dependency audit** at `/api/environment` — shows the real binary path, requirement,
  Windows/Linux install commands, fallback engine and numbered process steps for every tool.
- **Safe by design** — fixed tool registry, validated targets, `shell=False`, timeouts,
  authorization gate, `textContent` rendering, escaped reports, localhost binding by default.
- **Vercel-ready** — includes `vercel.json` (file-based Python function + rewrite to
  `/api`), `api/index.py` WSGI entry point, `.python-version` (Python 3.12), root
  `requirements.txt` and `.vercelignore`.

## Screenshots

All screenshots below were captured from the running app on `http://127.0.0.1:5000`.

### 1. Landing page — simple, clean, user-focused

![AbidRecon landing page](docs/screenshots/landing.png)

The landing page is deliberately minimal: nav (Tools, Console, Setup, About), Google
Translate language dropdown (8 languages), a short hero and its 4-step "How it works" card
with the larger AbidRecon logo (52 px in the navbar, 150 px in the hero card, 38 px in the
footer). The hero buttons jump straight to the console or the Setup page.

### 2. Tools with inline results

![Tool cards with inline latest result](docs/screenshots/tools-inline-result.png)

Every tool card is compact: icon, name, category badge, one plain-English sentence
describing what the tool does, a `Setup details` link to its `/setup#tool-<id>` card, and
`Run`. After a tool runs from its card, the latest result — status, summary, command line,
parsed JSON and collapsible raw output — is rendered directly below that card as
**Latest result**, and the page scrolls to it automatically. The same run is also stored in
the console history.

### 3. Setup & Dependencies page

![Setup and dependencies page](docs/screenshots/setup-page.png)

All dependency and process details live on `/setup`: the one-command quick start
(`python run.py` auto-installs missing Python packages), the Windows "Add python.exe to
PATH" tip, requirements, live audit summary (Python version, Python packages installed,
tools ready, fallback count, platform) and one card per tool with requirement, Windows
install command, Linux/macOS install command, "If missing" fallback and numbered process
steps. A "Re-run audit" button reloads the page for a fresh audit, and a short Vercel
deployment note at the bottom explains exactly which tools work online.

### 4. About page

![About page](docs/screenshots/about-page.png)

The `/about` page explains what AbidRecon is and how it works in four simple steps, shows
six things you can do with it (passive OSINT, active checks, inline results, HTML & PDF
reports, easy-to-read English UI, less setup), introduces the maker **Abid Iqbal** with his
experience, training and verifiable SkillFront ISO/IEC 27001 badge, and lists the safety
rules and the technology behind the app. The home page keeps only a brief About section
that links here.

### 5. Console results and HTML / PDF report download

![Console with HTML and PDF report buttons](docs/screenshots/console-report.png)

The console lists every scan for the current target with parsed JSON and raw output tabs,
copy buttons, duration and command line. The target box validates input as a bare domain or
IP, and active scans require the authorization checkbox. The top-right buttons download an
**HTML report** (`POST /api/report`) or a **PDF report** (`POST /api/report.pdf`). For this
screenshot the results panel was temporarily expanded and the floating shortcut hidden so
the report buttons and result cards are visible together.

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

Audit is performed live by `environment.py` when `/setup` is opened (or `GET /api/environment`
is called) and refreshing the page with "Re-run audit" takes a fresh snapshot.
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

Python packages checked: **Flask ✅, requests ✅, fpdf2 ✅, Pillow ✅** (Pillow is optional —
the app only checks it; PDF reports use `fpdf2`).
Binaries found: `ping`, `tracert`, `curl`. Missing: `traceroute`, `nmap`, `dig`, `whois`,
`subfinder`, `theHarvester`, `jq`, `php` — none of these block the app because every
missing binary has either a Python-native implementation or a documented fallback.

## Install & run

### Quick start — one command, dependencies installed automatically

```bash
git clone https://github.com/abid8670/abidrecon.git
cd abidrecon
python run.py
```

`run.py` checks whether `flask`, `requests` and `fpdf` can be imported. If any of them is
missing, it runs `python -m pip install -r requirements.txt` automatically, then starts
the app at **http://127.0.0.1:5000**. Open that address in your browser and use the app; no
separate install step is needed. If the automatic install fails (for example no internet
connection), the launcher stops and prints the exact manual pip command to run.

### Requirements

- **Python 3.10+** (tested on Python 3.13.7 on Windows)
- **Windows tip:** during Python installation, tick **“Add python.exe to PATH”** so the
  `python` command works in PowerShell or Command Prompt. If you already installed Python
  without it, re-run the installer and choose **Modify**, or use the `py` launcher instead.
- **Python packages** (installed automatically by `run.py`, or manually from `requirements.txt`):
  - `Flask>=3.0.0` — web framework and JSON API
  - `requests>=2.31.0` — crt.sh, HTTP headers, OSINT and Red Hawk aggregation
  - `fpdf2>=2.8.0` — PDF report generation (`POST /api/report.pdf`)
- **Optional system tools** (never required, never downloaded automatically — only needed
  if you want the real binaries instead of the native Python paths): `ping`,
  `tracert`/`traceroute`, `dig`, `whois`, `nmap`, `subfinder`, `theHarvester`. Ping and
  traceroute use the tools built into Windows, Linux and macOS; if they are missing, those
  two tools return a clear message instead of running. Install commands for every tool are
  listed on the app's **Setup** page (`/setup`) and in the audit table below.
- **Network access** — outbound DNS (UDP/TCP 53), HTTP/HTTPS (80/443) for crt.sh,
  DuckDuckGo and target web checks, and outbound TCP 43 for WHOIS.
- **Browser** — a modern browser for the UI; Google Translate is loaded from
  `translate.google.com` when the online language selector is used.

### Manual install (alternative)

```bash
git clone https://github.com/abid8670/abidrecon.git
cd abidrecon

# 1. Optional: create and activate a virtual environment
python -m venv .venv
# Windows (PowerShell):  .venv\Scripts\Activate.ps1
# Windows (cmd):         .venv\Scripts\activate.bat
# Linux / macOS:         source .venv/bin/activate

# 2. Install dependencies manually
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 3. Run the app
python app.py        # or: python run.py
# open http://127.0.0.1:5000
```

Alternative run commands from the repo root:

```bash
flask --app app run --host 127.0.0.1 --port 5000
```

If the app is inside a parent workspace folder as `recon_web/` (monorepo layout), run it as a
package instead:

```bash
python -m recon_web.app
# or
flask --app recon_web.app run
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
`RECON_MAX_SUBDOMAINS`, `RECON_SCAN_THREADS`, `RECON_DEBUG`.

## Vercel deployment

The repository is prepared for Vercel's Python serverless runtime. Files added for Vercel:

**Live production deployment:** <https://abidrecon-ydjv.vercel.app>
(Vercel project `abidrecon-ydjv`, region `iad1`).

| File | Purpose |
|---|---|
| `vercel.json` | Declares `api/index.py` as a file-based Python function (`maxDuration: 60`, excludes `tests/`, `docs/`, `run.py` and caches from the bundle) and rewrites every request path to `/api`. The Flask app inside the function then serves `/`, `/setup`, `/about`, `/static/*`, the API and the reports. |
| `api/index.py` | WSGI entry point. Vercel looks for the callable named `app`; this file adds the repo root to `sys.path` and imports `app` from `app.py` |
| `requirements.txt` | Root-level Python dependencies installed automatically by Vercel (`Flask`, `requests`, `fpdf2`) |
| `.python-version` | Pins Python `3.12` for the Vercel runtime |
| `.vercelignore` | Keeps caches, tests, virtualenvs and `.env` out of the deployment |

> **Framework preset must be “Other”.** This repo ships a hand-written `api/index.py`
> function plus a rewrite. If the Vercel project is set to the **Flask** preset, Vercel
> builds its own framework lambda and treats the rewrite as an internal Flask path, which
> makes every route return 404. In the dashboard use **Settings → Build & Deployment →
> Framework Preset → Other** (or leave it on Other when importing).

The app files use dual imports (`try: from .engine ... except ImportError: from engine ...`)
so the same code works both as `recon_web.*` and as the repo-root Vercel entry point.

### Option A — Vercel CLI (recommended)

```bash
# 1. Install the CLI (Node.js required)
npm install -g vercel

# 2. Log in once (opens the browser) — or set a valid VERCEL_TOKEN for CI
vercel login

# 3. Deploy from the repository root (the folder containing vercel.json)
cd abidrecon
vercel          # creates a preview deployment
vercel --prod   # promotes to production
```

If you use a token instead of interactive login:

```bash
export VERCEL_TOKEN=your_token_here        # PowerShell: $env:VERCEL_TOKEN="your_token_here"
vercel deploy --prod --yes --token "$VERCEL_TOKEN"
```

> Do not commit `VERCEL_TOKEN` or any `.env` file. The CLI link in `.vercel/` is
> git-ignored as well. If CLI login reports an invalid token, run `vercel login` again to
> generate a fresh session. A project-scoped token may print “This token can't read your
> account” for `vercel whoami` while still deploying fine from a linked folder.

### Option B — Vercel Dashboard (GitHub import)

1. Push this repository to GitHub and open <https://vercel.com/new>.
2. Import `abid8670/abidrecon`.
3. Framework preset: **Other**; Root Directory: `./`; no build command is needed.
4. Deploy. Vercel installs `requirements.txt` and uses `vercel.json` automatically.
   If the project was auto-detected as Flask, change Framework Preset to **Other** and
   redeploy (see the note above).

You can also test the serverless entry locally from the repo root:

```bash
python -c "from api.index import app; print(app.name)"   # should print: app
```

### What works on Vercel — and platform limits

- **Works online:** the full UI (home page, About page and Setup page with its live
  dependency audit), plain-English tool intros, Google Translate selector, DNS lookup,
  crt.sh subdomains, HTTP headers, Red Hawk aggregation, HTML and PDF reports, WHOIS (when
  outbound TCP 43 is open), and the Python fallback engines for subdomain enumeration,
  OSINT harvesting and port scanning. `run.py` is a local launcher only; Vercel installs
  `requirements.txt` itself.
- **Binaries are not installed on Vercel:** `ping`, `tracert`, `nmap`, `subfinder`,
  `theHarvester`, `dig` and `whois` binaries are absent in the serverless runtime. The app
  detects this and uses its documented fallbacks (TCP connect scan on the fixed port
  allowlist, crt.sh, DuckDuckGo + crt.sh, native Python DNS and a native WHOIS socket).
  The ping and traceroute active tools need their OS binary and report a clear
  “binary not available” message on Vercel; run the app locally for those two.
- **WHOIS over TCP 43:** some serverless platforms block outbound port 43. If it is blocked,
  the WHOIS tool returns a network error; DNS, HTTP and crt.sh tools continue to work.
- **Time limit:** `vercel.json` sets `maxDuration: 60` seconds. Very large batch scans can
  hit the platform limit; run tools individually if a batch times out.
- **No persistence:** scan results stay in the browser session and reports are generated
  in memory per request. Nothing is stored server-side.
- **Outbound internet required:** crt.sh, DuckDuckGo, target web requests and Google
  Translate are external services; if they are unreachable the affected tool shows an
  error while the rest of the app keeps working.

## SEO & AI discovery

- Server-rendered content (tool directory, FAQ, about) so search engines and AI crawlers can read it without running JavaScript.
- Canonical URL, Open Graph/Twitter cards with absolute image URLs, and a descriptive meta title/description.
- JSON-LD: `Person`, `SoftwareApplication` (feature list) and `FAQPage` (4 questions).
- `robots.txt` + `sitemap.xml`, `/llms.txt` for LLM crawlers, and `/api/tools` / `/api/environment` for machine-readable data.
- Semantic table of all 10 tools with categories, plain-English descriptions and setup links.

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
| `/` | GET | Clean web UI (home page) |
| `/setup` | GET | Setup & Dependencies page: quick start, requirements, live audit, per-tool install commands and process steps, Vercel note |
| `/about` | GET | About page: what AbidRecon is, how it works, what you can do, the maker (Abid Iqbal), safety and tech stack |
| `/api/tools` | GET | Tool metadata |
| `/api/environment` | GET | Live dependency audit (binaries, packages, requirements, steps) |
| `/health` | GET | Health check |
| `/robots.txt` | GET | Crawler instructions and sitemap reference |
| `/sitemap.xml` | GET | Sitemap listing `/`, `/setup` and `/about` |
| `/api/scan` | POST | `{tool, target, authorized}` → `ToolResult` JSON |
| `/api/report` | POST | `{results, target}` → standalone HTML report download |
| `/api/report.pdf` | POST | `{results, target}` → printable PDF report download (`fpdf2`) |

## Tests

```bash
# from the cloned repository root
python -m unittest discover -s tests -t . -v

# from a parent workspace where the repo folder is named recon_web/
python -m unittest discover -s recon_web/tests -t . -v
```

Tests cover target validation, the fixed tool registry, plain-English tool intros, the
dependency-audit matrix, the homepage SEO/brand/translate hooks, the simple home page (no
audit internals, links to `/setup` and `/about`), the Setup page content (including the
Windows PATH hint), the About page content, the sitemap listing all three pages, the
`run.py` auto-install launcher (mocked `find_spec`/`subprocess.check_call`), the HTML and
PDF report endpoints, and the Vercel deployment files and `vercel.json` configuration.

## About the maker

**Abid Iqbal** ([@abid8670](https://github.com/abid8670)) — Assistant Manager IT & Networks at
**Blue Group of Companies (Khilafat Cola)** since Oct 2025; IT Manager, Digital Transformation
Consultant and cyber security practitioner based in **Lahore, Pakistan**. 7+ years spanning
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

`/`, `/setup` and `/about` each ship with a descriptive `<title>` tag, meta description and
author metadata; the landing page adds Open Graph and Twitter cards, a canonical link to the
repository, semantic headings, image alt text and JSON-LD structured data describing both
**Abid Iqbal** (Person) and **AbidRecon** (SoftwareApplication).
`/robots.txt` and `/sitemap.xml` (listing `/`, `/setup` and `/about`) are available for
crawlers. Names used for indexing: “AbidRecon”, “Abid Iqbal” and “abid8670”.

## Credits

- **Application, design and code:** Abid Iqbal — https://github.com/abid8670
- **Certification:** ISO/IEC 27001 Information Security Associate™, SkillFront — https://www.skillfront.com/Badges/57568027990934

Educational use only. Authorized testing only.
