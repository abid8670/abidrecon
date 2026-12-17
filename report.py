"""Downloadable standalone HTML and PDF report builders."""

from datetime import datetime
from html import escape
from json import dumps

from fpdf import FPDF


def build_html(results, target):
    cards = []
    for result in results:
        data = dumps(result.get("data", {}), indent=2, ensure_ascii=False)
        status = result.get("status", "ok")
        color = "#2ecc71" if status == "ok" else "#e74c3c"
        cards.append(
            f"""
        <section class="card">
          <div class="card-head">
            <h3>{escape(result.get('title', result.get('tool', '')))}</h3>
            <span class="pill" style="background:{color}">{escape(status.upper())}</span>
          </div>
          <p class="meta">Target: {escape(result.get('target', ''))} &middot;
             Engine: {escape(result.get('engine', ''))} &middot;
             {result.get('duration', 0)}s &middot; {escape(result.get('timestamp', ''))}</p>
          {f"<p class='error'>{escape(result['error'])}</p>" if result.get('error') else ''}
          <h4>Parsed data</h4>
          <pre>{escape(data)}</pre>
          <h4>Raw output</h4>
          <pre>{escape(result.get('raw', ''))}</pre>
        </section>"""
        )

    body = "\n".join(cards) if cards else "<p>No scans in this session.</p>"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>AbidRecon Report - {escape(target or 'session')}</title>
<style>
body{{font-family:'Segoe UI',Arial,sans-serif;background:#0d1117;color:#c9d1d9;margin:0;padding:32px}}
h1{{margin:0 0 8px}} .sub{{color:#8b949e;margin-bottom:28px}}
.card{{background:#161b22;border:1px solid #30363d;border-radius:10px;padding:18px;margin-bottom:18px}}
.card-head{{display:flex;align-items:center;justify-content:space-between}} h3{{margin:0}}
.pill{{color:#fff;font-size:.72rem;font-weight:700;padding:4px 10px;border-radius:999px}}
.meta{{color:#8b949e;font-size:.82rem}}
.error{{color:#ff7b72}} h4{{margin:14px 0 6px;color:#8b949e;font-size:.78rem;text-transform:uppercase;letter-spacing:.06em}}
pre{{background:#010409;border:1px solid #21262d;border-radius:6px;padding:12px;overflow:auto;
white-space:pre-wrap;word-break:break-word;font-size:.8rem;color:#a5d6ff;max-height:420px}}
</style></head><body>
<h1>AbidRecon Report</h1>
<div class="sub">AbidRecon by Abid Iqbal &middot; Target: {escape(target or '—')} &middot; Generated: {datetime.now():%Y-%m-%d %H:%M:%S}
&middot; Tools: {len(results)}</div>
{body}
<footer style="color:#59636e;font-size:.76rem;margin-top:30px">
Authorized testing only. AbidRecon by Abid Iqbal is an educational OSINT/recon UI.
</footer></body></html>"""


def _pdf_safe(value):
    """Core PDF fonts are Latin-1; replace unsupported characters cleanly."""
    return str(value or "").encode("latin-1", "replace").decode("latin-1")


def build_pdf(results, target):
    """Build a compact, printable PDF report for one target/session."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(15, 23, 32)
    pdf.cell(0, 10, "AbidRecon Report", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(90, 100, 110)
    pdf.multi_cell(
        0,
        5,
        _pdf_safe(
            f"AbidRecon by Abid Iqbal  |  Target: {target or '-'}  |  Generated: {datetime.now():%Y-%m-%d %H:%M:%S}"
            f"  |  Tools: {len(results)}"
        ),
        new_x="LMARGIN",
        new_y="NEXT",
    )
    pdf.ln(3)
    pdf.set_draw_color(210, 218, 226)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(4)

    if not results:
        pdf.set_font("Helvetica", "", 10)
        pdf.multi_cell(0, 6, "No scans in this session.", new_x="LMARGIN", new_y="NEXT")

    for index, result in enumerate(results, 1):
        status = str(result.get("status", "ok")).upper()
        title = _pdf_safe(result.get("title", result.get("tool", "")))
        meta = _pdf_safe(
            f"Target: {result.get('target', '')}  |  Engine: {result.get('engine', '')}"
            f"  |  Duration: {result.get('duration', 0)}s  |  {result.get('timestamp', '')}"
        )

        pdf.set_font("Helvetica", "B", 12)
        pdf.set_text_color(15, 23, 32)
        pdf.multi_cell(0, 6, f"{index}. {title}  [{status}]", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(90, 100, 110)
        pdf.multi_cell(0, 4.5, meta, new_x="LMARGIN", new_y="NEXT")

        if result.get("error"):
            pdf.set_text_color(180, 35, 45)
            pdf.multi_cell(0, 4.5, _pdf_safe("Error: " + str(result["error"])), new_x="LMARGIN", new_y="NEXT")
        if result.get("summary"):
            pdf.set_text_color(20, 120, 85)
            pdf.multi_cell(0, 4.5, _pdf_safe("Summary: " + str(result["summary"])), new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Courier", "", 7.2)
        pdf.set_text_color(30, 40, 50)
        parsed = dumps(result.get("data", {}), indent=2, ensure_ascii=True)
        pdf.multi_cell(0, 3.8, _pdf_safe("Parsed data:\n" + parsed[:4000]), new_x="LMARGIN", new_y="NEXT")

        raw = str(result.get("raw", "") or "")
        if raw:
            pdf.ln(1)
            pdf.set_font("Courier", "", 6.8)
            pdf.set_text_color(70, 80, 90)
            pdf.multi_cell(0, 3.5, _pdf_safe("Raw output:\n" + raw[:3000]), new_x="LMARGIN", new_y="NEXT")

        pdf.ln(3)
        pdf.set_draw_color(225, 230, 235)
        pdf.line(10, pdf.get_y(), 200, pdf.get_y())
        pdf.ln(4)

    pdf.set_font("Helvetica", "", 7.5)
    pdf.set_text_color(110, 118, 128)
    pdf.multi_cell(
        0,
        4,
        "Authorized testing only. AbidRecon by Abid Iqbal is an educational OSINT/recon UI. "
        "Only scan systems you own or have written permission to test.",
        new_x="LMARGIN",
        new_y="NEXT",
    )
    return bytes(pdf.output())
