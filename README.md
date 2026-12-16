# ReconDesk — Flask Web Reconnaissance Console

A small, friendly web UI that puts the commands from
[farzeen-ali/Reconnaissance-for-Information-Gathering](https://github.com/farzeen-ali/Reconnaissance-for-Information-Gathering)
behind a browser. Type a domain, click a tool, see clean structured results.

> ⚠️ **Authorized testing only.** Active tools (ping, traceroute, port scan)
> require an explicit permission checkbox. Never point this at systems you do
> not own or have written permission to test.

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

## Install & run

```bash
cd recon_web
python -m pip install -r requirements.txt
python -m recon_web.app
# open http://127.0.0.1:5000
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
| `/health` | GET | Health check |
| `/api/scan` | POST | `{tool, target, authorized}` → `ToolResult` JSON |
| `/api/report` | POST | `{results, target}` → standalone HTML report |

## Tests

```bash
# from the workspace root
python -m unittest discover -s recon_web/tests -t . -v
```
