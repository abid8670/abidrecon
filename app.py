"""ReconDesk — Flask web UI for the reconnaissance cheatsheet commands."""

from flask import Flask, jsonify, render_template, request, Response

from .config import SETTINGS
from .engine import TOOLS_BY_ID, run_tool, tool_metadata
from .report import build_html
from .utils import validate_target

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024


@app.get("/")
def index():
    return render_template(
        "index.html",
        tools=tool_metadata(),
        settings=SETTINGS,
    )


@app.get("/api/tools")
def api_tools():
    return jsonify(tools=tool_metadata())


@app.get("/health")
def health():
    return jsonify(status="ok", service="ReconDesk")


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
        headers={"Content-Disposition": 'attachment; filename="recondesk_report.html"'},
    )


if __name__ == "__main__":
    app.run(
        host=SETTINGS.host,
        port=SETTINGS.port,
        threaded=True,
        debug=SETTINGS.debug,
        use_reloader=False,
    )
