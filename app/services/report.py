import html
from datetime import datetime, timezone

def build_html(topic: str, analysis: dict, items: list[dict], research_id: str) -> str:
    esc = html.escape
    def section(title, body):
        return f"<section><h2>{esc(title)}</h2>{body}</section>"
    findings = "".join(
        f"<li><strong>{esc(x.get('finding',''))}</strong> "
        f"<small>Confidence: {esc(x.get('confidence','unknown'))} · Evidence: {esc(', '.join(x.get('evidence_ids',[])))}</small></li>"
        for x in analysis.get("key_findings", [])
    ) or "<li>No supported findings returned.</li>"
    themes = "".join(
        f"<li><strong>{esc(x.get('theme',''))}</strong><p>{esc(x.get('description',''))}</p></li>"
        for x in analysis.get("themes", [])
    ) or "<li>No themes identified.</li>"
    pains = "".join(f"<li>{esc(x.get('pain_point',''))}</li>" for x in analysis.get("pain_points", [])) or "<li>None identified.</li>"
    opportunities = "".join(
        f"<li><strong>{esc(x.get('opportunity',''))}</strong><p>{esc(x.get('rationale',''))}</p></li>"
        for x in analysis.get("opportunities", [])
    ) or "<li>None identified.</li>"
    source_rows = []
    for i, item in enumerate(items, 1):
        url = item.get("url")
        link = f'<a href="{esc(url, quote=True)}" rel="noopener noreferrer">{esc(url)}</a>' if url else "No source URL returned"
        source_rows.append(
            f"<tr><td>S{i}</td><td>{esc(item.get('source',''))}</td>"
            f"<td>{esc(item.get('title',''))}</td><td>{link}</td></tr>"
        )
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Research report — {esc(topic)}</title>
<style>
:root{{--ink:#172033;--muted:#64748b;--line:#e2e8f0;--brand:#2563eb}}
*{{box-sizing:border-box}}body{{margin:0;background:#f8fafc;color:var(--ink);font:16px/1.6 Inter,system-ui,sans-serif}}
main{{max-width:1000px;margin:36px auto;padding:0 20px}}header,.panel{{background:#fff;border:1px solid var(--line);border-radius:16px;padding:26px;margin-bottom:18px}}
h1{{font-size:30px;line-height:1.2;margin:0 0 8px}}h2{{font-size:20px;margin:0 0 12px}}p,small,.meta{{color:var(--muted)}}section{{margin:22px 0}}li{{margin:9px 0}}a{{color:var(--brand);overflow-wrap:anywhere}}table{{width:100%;border-collapse:collapse;font-size:14px}}th,td{{padding:10px;text-align:left;border-bottom:1px solid var(--line)}}th{{background:#f1f5f9}}
.pill{{display:inline-block;padding:3px 9px;border-radius:99px;background:#eff6ff;color:#1d4ed8;font-size:12px}}
@media(max-width:650px){{table{{display:block;overflow:auto}}h1{{font-size:24px}}}}
</style></head><body><main>
<header><span class="pill">MachinaOne Research Intelligence</span><h1>{esc(topic)}</h1>
<div class="meta">Research ID: {esc(research_id)} · Generated {datetime.now(timezone.utc).isoformat()}</div></header>
<div class="panel">{section("Executive summary", f"<p>{esc(analysis.get('executive_summary','No summary generated.'))}</p>")}
{section("Key findings", f"<ul>{findings}</ul>")}
{section("Themes", f"<ul>{themes}</ul>")}
{section("Pain points", f"<ul>{pains}</ul>")}
{section("Opportunities", f"<ul>{opportunities}</ul>")}
{section("Limitations", "<ul>" + "".join(f"<li>{esc(x)}</li>" for x in analysis.get("limitations", [])) + "</ul>")}
</div><div class="panel"><h2>Collected sources ({len(items)})</h2><table><thead><tr><th>ID</th><th>Source</th><th>Title</th><th>URL</th></tr></thead><tbody>{''.join(source_rows)}</tbody></table></div>
<footer class="meta">Evidence is limited to records returned by the selected ScrapeAtlas endpoints. Partial coverage may omit source records.</footer>
</main></body></html>"""
