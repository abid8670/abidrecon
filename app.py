"""AbidRecon — Flask web UI for classic reconnaissance commands."""

from flask import Flask, jsonify, render_template, request, Response

try:  # package import (tests, `python -m recon_web.app`)
    from .config import SETTINGS
    from .engine import TOOLS_BY_ID, run_tool, tool_metadata
    from .environment import environment_report
    from .report import build_html, build_pdf
    from .utils import validate_target
except ImportError:  # repo-root import (Vercel `api/index.py`)
    from config import SETTINGS
    from engine import TOOLS_BY_ID, run_tool, tool_metadata
    from environment import environment_report
    from report import build_html, build_pdf
    from utils import validate_target

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024


@app.get("/")
def index():
    return render_template("index.html", tools=tool_metadata())


@app.get("/setup")
def setup():
    env = environment_report()
    packages = env.get("packages", {})
    return render_template(
        "setup.html",
        environment=env,
        installed_packages=sum(1 for value in packages.values() if value),
        total_packages=len(packages),
    )


@app.get("/about")
def about():
    return render_template("about.html")


@app.get("/api/tools")
def api_tools():
    return jsonify(tools=tool_metadata())


@app.get("/api/environment")
def api_environment():
    return jsonify(environment_report())


@app.get("/health")
def health():
    return jsonify(status="ok", service="AbidRecon")


@app.post("/api/scan")
def api_scan():
    payload = request.get_json(silent=True) or {}
    tool_id = str(payload.get("tool", "")).strip()
    authorized = bool(payload.get("authorized"))

    spec = TOOLS_BY_ID.get(tool_id)
    if spec is None:
        return jsonify(error=f"Unknown tool: {tool_id}"), 400

    try:
        target = validate_target(str(payload.get("target", "")))
    except ValueError as exc:
        return jsonify(error=str(exc)), 400

    if spec.category == "active" and not authorized:
        return jsonify(
            error="Active tools (ping / traceroute / nmap) require permission confirmation.",
            tool=tool_id,
        ), 403

    try:
        result = run_tool(tool_id, target, SETTINGS)
    except Exception as exc:  # keep the UI alive if one tool fails unexpectedly
        return jsonify(error=f"Tool crashed: {exc}", tool=tool_id), 500

    return jsonify(result.to_dict())


@app.get("/robots.txt")
def robots():
    body = "User-agent: *\nAllow: /\nSitemap: " + request.host_url + "sitemap.xml\n"
    return Response(body, mimetype="text/plain; charset=utf-8")


@app.get("/sitemap.xml")
def sitemap():
    from datetime import datetime

    loc = request.host_url.rstrip("/")
    today = f"{datetime.now():%Y-%m-%d}"
    pages = (
        ("/", "1.0", "weekly"),
        ("/setup", "0.6", "monthly"),
        ("/about", "0.7", "monthly"),
    )
    entries = "\n".join(
        f"  <url><loc>{loc}{path}</loc><lastmod>{today}</lastmod>"
        f"<changefreq>{freq}</changefreq><priority>{priority}</priority></url>"
        for path, priority, freq in pages
    )
    body = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{entries}\n"
        "</urlset>\n"
    )
    return Response(body, mimetype="application/xml; charset=utf-8")


@app.post("/api/report")
def api_report():
    payload = request.get_json(silent=True) or {}
    results = payload.get("results") or []
    target = str(payload.get("target", ""))
    if not isinstance(results, list):
        return jsonify(error="results must be a list"), 400
    html = build_html(results[:100], target)
    return Response(
        html,
        mimetype="text/html; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="abidrecon_report.html"'},
    )


@app.post("/api/report.pdf")
def api_report_pdf():
    payload = request.get_json(silent=True) or {}
    results = payload.get("results") or []
    target = str(payload.get("target", ""))
    if not isinstance(results, list):
        return jsonify(error="results must be a list"), 400
    try:
        pdf = build_pdf(results[:100], target)
    except Exception as exc:
        return jsonify(error=f"PDF generation failed: {exc}"), 500
    return Response(
        pdf,
        mimetype="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="abidrecon_report.pdf"'},
    )


if __name__ == "__main__":
    app.run(
        host=SETTINGS.host,
        port=SETTINGS.port,
        threaded=True,
        debug=SETTINGS.debug,
        use_reloader=False,
    )
