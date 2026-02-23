"""Render a ClientBrief as a self-contained, styled HTML report."""

from __future__ import annotations

import html
from datetime import datetime

from .schema import ClientBrief


def _e(text: str) -> str:
    """Escape HTML entities."""
    return html.escape(str(text))


def _confidence_badge(score: float) -> str:
    if score >= 0.7:
        color, label = "#16a34a", "High"
    elif score >= 0.4:
        color, label = "#ca8a04", "Medium"
    else:
        color, label = "#dc2626", "Low"
    return (
        f'<span class="badge" style="background:{color}">'
        f'{label} ({score:.0%})</span>'
    )


def _ev_refs(ids: list[str]) -> str:
    if not ids:
        return ""
    refs = " ".join(f'<a href="#evidence" class="ev-ref">{_e(eid)}</a>' for eid in ids)
    return f' <span class="ev-refs">[{refs}]</span>'


def _pill(text: str, color: str = "#e2e8f0") -> str:
    return f'<span class="pill" style="background:{color}">{_e(text)}</span>'


def render(brief: ClientBrief) -> str:
    """Return a complete HTML document string for the brief."""
    c = brief.company
    bv = brief.brand_voice
    bd = brief.brand_design
    comp = brief.competition
    swot = brief.swot
    inits = brief.strategic_initiatives_top3
    mm = brief.market_position_and_momentum
    recs = brief.marketing_recommendations
    sov = brief.share_of_voice

    # Use brand colors for theming (fallback to defaults)
    primary = bd.colors.primary_background.hex or "#0f172a"
    accent = bd.colors.accent.hex or "#2563eb"
    secondary = bd.colors.secondary_background.hex or "#334155"

    parts: list[str] = []
    parts.append(_head(c.name, primary, accent, secondary))
    parts.append(_hero(c, brief.generated_at, primary, accent))
    parts.append('<main class="container">')

    # Brand Voice
    parts.append(_section_brand_voice(bv))

    # Brand Design
    parts.append(_section_brand_design(bd))

    # Competition
    parts.append(_section_competition(comp))

    # SWOT
    parts.append(_section_swot(swot))

    # Strategic Initiatives
    parts.append(_section_initiatives(inits))

    # Market Momentum
    parts.append(_section_momentum(mm))

    # Marketing Recommendations
    parts.append(_section_recommendations(recs))

    # Share of Voice
    parts.append(_section_sov(sov))

    # Sources & Evidence
    parts.append(_section_sources(brief))

    parts.append("</main>")
    parts.append(_footer(brief))
    parts.append("</body></html>")

    return "\n".join(parts)


# ======================================================================
# Head & Hero
# ======================================================================

def _head(company_name: str, primary: str, accent: str, secondary: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Client Intelligence Brief — {_e(company_name)}</title>
<style>
:root {{
  --primary: {primary};
  --accent: {accent};
  --secondary: {secondary};
  --bg: #f8fafc;
  --card: #ffffff;
  --text: #1e293b;
  --muted: #64748b;
  --border: #e2e8f0;
  --radius: 8px;
}}
* {{ margin:0; padding:0; box-sizing:border-box; }}
body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        background: var(--bg); color: var(--text); line-height:1.6; }}
.container {{ max-width:1100px; margin:0 auto; padding:0 24px 60px; }}
.hero {{ background: linear-gradient(135deg, var(--primary), var(--secondary));
         color: #fff; padding: 48px 24px 36px; margin-bottom:32px; }}
.hero h1 {{ font-size:2.2rem; font-weight:700; margin-bottom:8px; }}
.hero .meta {{ opacity:0.85; font-size:0.95rem; }}
.hero .pills {{ margin-top:12px; display:flex; flex-wrap:wrap; gap:8px; }}
.hero .pill {{ background:rgba(255,255,255,0.18); color:#fff; padding:4px 12px;
               border-radius:20px; font-size:0.82rem; }}
section {{ background: var(--card); border:1px solid var(--border); border-radius:var(--radius);
           padding:28px 32px; margin-bottom:20px; }}
section h2 {{ font-size:1.35rem; color: var(--primary); margin-bottom:16px;
              padding-bottom:8px; border-bottom:2px solid var(--accent); display:flex;
              align-items:center; gap:10px; }}
section h3 {{ font-size:1.05rem; margin:18px 0 10px; color: var(--secondary); }}
.badge {{ display:inline-block; padding:2px 10px; border-radius:12px; color:#fff;
          font-size:0.75rem; font-weight:600; vertical-align:middle; margin-left:8px; }}
.pill {{ display:inline-block; padding:3px 10px; border-radius:14px; font-size:0.8rem;
         margin:2px 4px 2px 0; }}
.ev-refs {{ font-size:0.72rem; }}
.ev-ref {{ color: var(--accent); text-decoration:none; font-size:0.72rem; }}
.ev-ref:hover {{ text-decoration:underline; }}
table {{ width:100%; border-collapse:collapse; margin:10px 0; font-size:0.9rem; }}
th {{ text-align:left; padding:8px 12px; background:#f1f5f9; border-bottom:2px solid var(--border);
      font-weight:600; font-size:0.82rem; text-transform:uppercase; color:var(--muted); }}
td {{ padding:8px 12px; border-bottom:1px solid var(--border); vertical-align:top; }}
tr:hover td {{ background:#f8fafc; }}
.color-swatch {{ display:inline-block; width:28px; height:28px; border-radius:4px;
                 border:1px solid #ccc; vertical-align:middle; margin-right:8px; }}
.grid-2 {{ display:grid; grid-template-columns:1fr 1fr; gap:16px; }}
.grid-4 {{ display:grid; grid-template-columns:1fr 1fr; gap:12px; }}
@media(min-width:768px) {{ .grid-4 {{ grid-template-columns:repeat(4,1fr); }} }}
.swot-card {{ padding:16px; border-radius:var(--radius); min-height:120px; }}
.swot-card h4 {{ font-size:0.9rem; margin-bottom:8px; text-transform:uppercase; }}
.swot-card ul {{ font-size:0.85rem; padding-left:18px; }}
.swot-card li {{ margin-bottom:4px; }}
.signal-momentum {{ color:#16a34a; font-weight:600; }}
.signal-risk {{ color:#dc2626; font-weight:600; }}
.signal-neutral {{ color:#ca8a04; font-weight:600; }}
.bar {{ height:20px; border-radius:4px; display:inline-block; vertical-align:middle; }}
.program-card {{ border:1px solid var(--border); border-radius:var(--radius); padding:20px;
                 margin-bottom:16px; }}
.program-card h4 {{ color:var(--accent); margin-bottom:6px; }}
.kv {{ display:flex; gap:6px; margin-bottom:4px; font-size:0.88rem; }}
.kv .k {{ font-weight:600; min-width:120px; color:var(--muted); }}
.playbook {{ background:#f0f9ff; border:1px solid #bae6fd; border-radius:var(--radius);
             padding:12px 16px; margin-top:10px; }}
.playbook h5 {{ font-size:0.82rem; color:var(--accent); margin-bottom:6px; }}
.footer {{ text-align:center; padding:24px; font-size:0.8rem; color:var(--muted); }}
details {{ margin:4px 0; }}
summary {{ cursor:pointer; font-weight:600; font-size:0.9rem; }}
.source-table td {{ font-size:0.82rem; }}
.source-table a {{ color:var(--accent); word-break:break-all; }}
</style>
</head>
<body>"""


def _hero(c, generated_at: str, primary: str, accent: str) -> str:
    ts = generated_at[:19].replace("T", " ") if generated_at else "—"
    pills = "".join(f'<span class="pill">{_e(o)}</span>' for o in c.key_offerings[:6])
    return f"""<div class="hero">
  <div class="container">
    <h1>{_e(c.name)}</h1>
    <div class="meta">
      {_e(c.domain)} &middot; {_e(c.ticker or 'Private')} &middot; {_e(c.headquarters)}<br>
      {_e(c.industry)}<br>
      <em>{_e(c.description)}</em>
    </div>
    <div class="pills">{pills}</div>
    <div class="meta" style="margin-top:12px;opacity:0.65;font-size:0.8rem;">
      Generated {ts} UTC &middot; Schema v1.0.0
    </div>
  </div>
</div>"""


# ======================================================================
# Sections
# ======================================================================

def _section_brand_voice(bv) -> str:
    rows = ""
    for ta in bv.tone_attributes:
        pct = int(ta.weight_0_to_1 * 100)
        rows += f"""<tr>
          <td><strong>{_e(ta.attribute)}</strong>{_ev_refs(ta.evidence_ids)}</td>
          <td style="width:50%">
            <div style="background:#e2e8f0;border-radius:4px;height:20px;width:100%">
              <div class="bar" style="width:{pct}%;background:var(--accent)"></div>
            </div>
          </td>
          <td style="width:50px;text-align:right">{pct}%</td>
        </tr>"""

    pillars = ""
    for mp in bv.messaging_pillars:
        pts = "".join(f"<li>{_e(p)}</li>" for p in mp.proof_points)
        pillars += f"""<div style="margin-bottom:12px">
          <strong>{_e(mp.pillar)}</strong>{_ev_refs(mp.evidence_ids)}<br>
          <span style="color:var(--muted);font-size:0.88rem">{_e(mp.what_it_means)}</span>
          <ul style="font-size:0.85rem;margin-top:4px;padding-left:18px">{pts}</ul>
        </div>"""

    preferred = " ".join(_pill(w, "#dbeafe") for w in bv.lexicon.preferred_words)
    avoid = " ".join(_pill(w, "#fee2e2") for w in bv.lexicon.words_to_avoid)
    taglines = " ".join(f"<em>&ldquo;{_e(t)}&rdquo;</em> &nbsp;" for t in bv.lexicon.taglines_observed)

    dos = "".join(f"<li>{_e(d)}</li>" for d in bv.style_rules.do)
    donts = "".join(f"<li>{_e(d)}</li>" for d in bv.style_rules.dont)
    examples = "".join(f"<li><em>{_e(s)}</em></li>" for s in bv.style_rules.example_sentences_in_brand_voice)

    return f"""<section>
      <h2>Brand Voice {_confidence_badge(bv.confidence.score_0_to_1)}</h2>
      <p>{_e(bv.summary)}</p>
      <h3>Tone Attributes</h3>
      <table>{rows}</table>
      <h3>Messaging Pillars</h3>
      {pillars}
      <h3>Lexicon</h3>
      <p><strong>Preferred:</strong> {preferred}</p>
      <p style="margin-top:6px"><strong>Avoid:</strong> {avoid}</p>
      <p style="margin-top:6px"><strong>Taglines:</strong> {taglines}</p>
      <div class="grid-2" style="margin-top:14px">
        <div><h3>Do</h3><ul style="font-size:0.88rem;padding-left:18px">{dos}</ul></div>
        <div><h3>Don't</h3><ul style="font-size:0.88rem;padding-left:18px">{donts}</ul></div>
      </div>
      {f'<h3>Example Sentences</h3><ul style="font-size:0.88rem;padding-left:18px">{examples}</ul>' if examples else ''}
    </section>"""


def _section_brand_design(bd) -> str:
    colors_html = ""
    for label, ct in [("Primary", bd.colors.primary_background),
                      ("Secondary", bd.colors.secondary_background),
                      ("Accent", bd.colors.accent)]:
        swatch = f'<span class="color-swatch" style="background:{ct.hex or "#ccc"}"></span>' if ct.hex else ""
        conf = _confidence_badge(ct.confidence_0_to_1) if ct.hex else ""
        colors_html += f"""<tr>
          <td>{swatch}<strong>{_e(label)}</strong></td>
          <td><code>{_e(ct.hex or '—')}</code></td>
          <td>{_e(ct.source_method or '—')}</td>
          <td>{conf}{_ev_refs(ct.evidence_ids)}</td>
        </tr>"""

    fonts_html = ""
    for label, ft in [("Primary", bd.fonts.primary), ("Secondary", bd.fonts.secondary)]:
        if ft.name:
            conf = _confidence_badge(ft.confidence_0_to_1)
            fonts_html += f"""<tr>
              <td><strong>{_e(label)}</strong></td>
              <td>{_e(ft.name)}</td>
              <td><code>{_e(ft.css_stack[:60])}</code></td>
              <td>{_e(ft.type)}</td>
              <td>{conf}{_ev_refs(ft.evidence_ids)}</td>
            </tr>"""

    return f"""<section>
      <h2>Brand Design</h2>
      <h3>Colors</h3>
      <table>
        <tr><th>Role</th><th>Hex</th><th>Method</th><th>Confidence</th></tr>
        {colors_html}
      </table>
      <h3>Fonts</h3>
      <table>
        <tr><th>Role</th><th>Font</th><th>CSS Stack</th><th>Type</th><th>Confidence</th></tr>
        {fonts_html}
      </table>
    </section>"""


def _section_competition(comp) -> str:
    companies = ""
    for cc in comp.competing_companies_top5:
        companies += f"""<tr>
          <td><strong>{_e(cc.name)}</strong></td>
          <td>{_e(cc.why_competitor)}{_ev_refs(cc.evidence_ids)}</td>
          <td>{_confidence_badge(cc.confidence_0_to_1)}</td>
        </tr>"""

    products = ""
    for cp in comp.competing_products_top5:
        products += f"""<tr>
          <td><strong>{_e(cp.product)}</strong></td>
          <td>{_e(cp.vendor)}</td>
          <td>{_e(cp.why_alternative)}{_ev_refs(cp.evidence_ids)}</td>
          <td>{_confidence_badge(cp.confidence_0_to_1)}</td>
        </tr>"""

    return f"""<section>
      <h2>Competitive Landscape</h2>
      <h3>Top 5 Competing Companies</h3>
      <table>
        <tr><th>Company</th><th>Why Competitor</th><th>Confidence</th></tr>
        {companies}
      </table>
      <h3>Top 5 Competing Products</h3>
      <table>
        <tr><th>Product</th><th>Vendor</th><th>Why Alternative</th><th>Confidence</th></tr>
        {products}
      </table>
    </section>"""


def _section_swot(swot) -> str:
    def _items(lst, color):
        lis = ""
        for item in lst:
            tag = ' <em style="font-size:0.75rem;opacity:0.7">(inferred)</em>' if item.is_inference else ""
            lis += f"<li>{_e(item.point)}{tag}{_ev_refs(item.evidence_ids)}</li>"
        return lis

    return f"""<section>
      <h2>SWOT Analysis {_confidence_badge(swot.confidence.score_0_to_1)}</h2>
      <div class="grid-4">
        <div class="swot-card" style="background:#f0fdf4;border:1px solid #bbf7d0">
          <h4 style="color:#16a34a">Strengths</h4>
          <ul>{_items(swot.strengths, "#16a34a")}</ul>
        </div>
        <div class="swot-card" style="background:#fef2f2;border:1px solid #fecaca">
          <h4 style="color:#dc2626">Weaknesses</h4>
          <ul>{_items(swot.weaknesses, "#dc2626")}</ul>
        </div>
        <div class="swot-card" style="background:#eff6ff;border:1px solid #bfdbfe">
          <h4 style="color:#2563eb">Opportunities</h4>
          <ul>{_items(swot.opportunities, "#2563eb")}</ul>
        </div>
        <div class="swot-card" style="background:#fefce8;border:1px solid #fef08a">
          <h4 style="color:#ca8a04">Threats</h4>
          <ul>{_items(swot.threats, "#ca8a04")}</ul>
        </div>
      </div>
    </section>"""


def _section_initiatives(inits) -> str:
    cards = ""
    for i, init in enumerate(inits, 1):
        impls = "".join(f"<li>{_e(m)}</li>" for m in init.marketing_implications)
        cards += f"""<div class="program-card">
          <h4>{i}. {_e(init.initiative)} {_pill(init.time_horizon, '#dbeafe')}</h4>
          <div class="kv"><span class="k">What:</span><span>{_e(init.what)}</span></div>
          <div class="kv"><span class="k">Why Now:</span><span>{_e(init.why_now)}</span></div>
          <div style="margin-top:6px"><strong style="font-size:0.88rem">Marketing Implications:</strong>
            <ul style="font-size:0.85rem;padding-left:18px;margin-top:4px">{impls}</ul>
          </div>
          <div style="margin-top:4px;font-size:0.8rem;color:var(--muted)">
            {_confidence_badge(init.confidence_0_to_1)}{_ev_refs(init.evidence_ids)}
          </div>
        </div>"""

    return f"""<section>
      <h2>Strategic Initiatives (Top 3)</h2>
      {cards}
    </section>"""


def _section_momentum(mm) -> str:
    headline_rows = ""
    for hl in mm.top_headlines_0_to_5:
        sig_cls = f"signal-{hl.signal}"
        link = f'<a href="{_e(hl.url)}" target="_blank">{_e(hl.title[:80])}</a>' if hl.url else _e(hl.title)
        headline_rows += f"""<tr>
          <td>{link}</td>
          <td>{_e(hl.date)}</td>
          <td>{_e(hl.outlet)}</td>
          <td><span class="{sig_cls}">{_e(hl.signal)}</span></td>
          <td style="font-size:0.82rem">{_e(hl.summary_2_to_3_sentences)}</td>
        </tr>"""

    momentum_prods = ""
    for mp in mm.signals.momentum_products:
        momentum_prods += f"<li><strong>{_e(mp.name)}</strong>: {_e(mp.why)}{_ev_refs(mp.evidence_ids)}</li>"
    flagging_prods = ""
    for fp in mm.signals.flagging_products:
        flagging_prods += f"<li><strong>{_e(fp.name)}</strong>: {_e(fp.why)}{_ev_refs(fp.evidence_ids)}</li>"

    return f"""<section>
      <h2>Market Position &amp; Momentum {_confidence_badge(mm.confidence.score_0_to_1)}</h2>
      <p>{_e(mm.summary)}</p>
      <div class="grid-2" style="margin:14px 0">
        <div>
          <h3 class="signal-momentum">Momentum Products</h3>
          <ul style="font-size:0.88rem;padding-left:18px">{momentum_prods or '<li>None identified</li>'}</ul>
        </div>
        <div>
          <h3 class="signal-risk">Flagging Products</h3>
          <ul style="font-size:0.88rem;padding-left:18px">{flagging_prods or '<li>None identified</li>'}</ul>
        </div>
      </div>
      <h3>Key Headlines</h3>
      <table>
        <tr><th>Title</th><th>Date</th><th>Outlet</th><th>Signal</th><th>Summary</th></tr>
        {headline_rows}
      </table>
    </section>"""


def _section_recommendations(recs) -> str:
    # Personas
    persona_cards = ""
    for p in recs.persona_targets:
        pains = "".join(f"<li>{_e(pp)}</li>" for pp in p.pain_points)
        needs = "".join(f"<li>{_e(n)}</li>" for n in p.content_needs)
        stages = " ".join(_pill(s, "#dbeafe") for s in p.funnel_stages)
        persona_cards += f"""<div style="border:1px solid var(--border);border-radius:var(--radius);padding:14px;margin-bottom:10px">
          <strong>{_e(p.persona)}</strong> {stages}
          <div class="grid-2" style="margin-top:8px">
            <div><em style="font-size:0.82rem;color:var(--muted)">Pain Points:</em>
              <ul style="font-size:0.85rem;padding-left:18px">{pains}</ul></div>
            <div><em style="font-size:0.82rem;color:var(--muted)">Content Needs:</em>
              <ul style="font-size:0.85rem;padding-left:18px">{needs}</ul></div>
          </div>
        </div>"""

    # Programs
    program_cards = ""
    for prog in recs.recommended_programs:
        formats = " ".join(_pill(f) for f in prog.formats)
        speakers = " ".join(_pill(s, "#fef3c7") for s in prog.speaker_types)
        topics = " ".join(_pill(t, "#e0e7ff") for t in prog.topic_clusters)
        repurpose = "".join(f"<li>{_e(r)}</li>" for r in prog.repurposing_plan)

        playbook_html = ""
        if prog.on24_playbook:
            pb_rows = ""
            for pb in prog.on24_playbook:
                pb_rows += f"""<tr>
                  <td><strong>{_e(pb.capability)}</strong></td>
                  <td>{_e(pb.how_to_use)}</td>
                  <td>{_e(pb.success_metric)}</td>
                </tr>"""
            playbook_html = f"""<div class="playbook">
              <h5>ON24 Playbook</h5>
              <table style="font-size:0.82rem">
                <tr><th>Capability</th><th>How to Use</th><th>Success Metric</th></tr>
                {pb_rows}
              </table>
            </div>"""

        events_note = ""
        if prog.if_events_list_used.used:
            events_note = f'<div style="margin-top:8px;font-size:0.82rem;color:var(--accent)">Events list used: {_e(prog.if_events_list_used.notes)}</div>'

        program_cards += f"""<div class="program-card">
          <h4>{_e(prog.program_name)} {_pill(prog.funnel_stage, '#dbeafe')}</h4>
          <div class="kv"><span class="k">Objective:</span><span>{_e(prog.objective)}</span></div>
          <div class="kv"><span class="k">Cadence:</span><span>{_e(prog.cadence)}</span></div>
          <div style="margin:6px 0"><strong style="font-size:0.82rem">Formats:</strong> {formats}</div>
          <div style="margin:6px 0"><strong style="font-size:0.82rem">Speaker Types:</strong> {speakers}</div>
          <div style="margin:6px 0"><strong style="font-size:0.82rem">Topic Clusters:</strong> {topics}</div>
          <details><summary style="font-size:0.85rem">Repurposing Plan</summary>
            <ul style="font-size:0.82rem;padding:8px 18px">{repurpose}</ul></details>
          {playbook_html}
          {events_note}
        </div>"""

    # KPIs
    primary_kpis = "".join(f"<li>{_e(k)}</li>" for k in recs.measurement_plan.primary_kpis)
    secondary_kpis = "".join(f"<li>{_e(k)}</li>" for k in recs.measurement_plan.secondary_kpis)
    benchmarks = "".join(f"<li>{_e(b)}</li>" for b in recs.measurement_plan.recommended_benchmarks)

    return f"""<section>
      <h2>Marketing Recommendations {_confidence_badge(recs.confidence.score_0_to_1)}</h2>
      <h3>Target Personas</h3>
      {persona_cards}
      <h3>Recommended Programs</h3>
      {program_cards}
      <h3>Measurement Plan</h3>
      <div class="grid-2">
        <div>
          <strong style="font-size:0.88rem">Primary KPIs:</strong>
          <ul style="font-size:0.85rem;padding-left:18px">{primary_kpis or '<li>—</li>'}</ul>
          <strong style="font-size:0.88rem">Secondary KPIs:</strong>
          <ul style="font-size:0.85rem;padding-left:18px">{secondary_kpis or '<li>—</li>'}</ul>
        </div>
        <div>
          <strong style="font-size:0.88rem">Benchmarks:</strong>
          <ul style="font-size:0.85rem;padding-left:18px">{benchmarks or '<li>—</li>'}</ul>
        </div>
      </div>
    </section>"""


def _section_sov(sov) -> str:
    # SEO SOV bar chart
    seo_bars = ""
    max_share = max((r.share_percent for r in sov.seo_sov.results), default=1) or 1
    for r in sov.seo_sov.results:
        w = int(r.share_percent / max_share * 100)
        seo_bars += f"""<tr>
          <td style="width:30%"><strong>#{r.rank}</strong> {_e(r.entity)}</td>
          <td><div style="background:#e2e8f0;border-radius:4px;height:22px">
            <div class="bar" style="width:{w}%;background:var(--accent)"></div>
          </div></td>
          <td style="width:70px;text-align:right">{r.share_percent:.1f}%</td>
        </tr>"""

    seo_keywords = " ".join(_pill(k) for k in sov.seo_sov.keyword_basket[:20])
    seo_caveats = "".join(f"<li>{_e(c)}</li>" for c in sov.seo_sov.caveats)

    # LLM SOV bar chart
    llm_bars = ""
    max_share_llm = max((r.share_percent for r in sov.llm_sov.results), default=1) or 1
    for r in sov.llm_sov.results:
        w = int(r.share_percent / max_share_llm * 100)
        llm_bars += f"""<tr>
          <td style="width:30%"><strong>#{r.rank}</strong> {_e(r.entity)}</td>
          <td><div style="background:#e2e8f0;border-radius:4px;height:22px">
            <div class="bar" style="width:{w}%;background:#8b5cf6"></div>
          </div></td>
          <td style="width:70px;text-align:right">{r.share_percent:.1f}%</td>
        </tr>"""

    llm_caveats = "".join(f"<li>{_e(c)}</li>" for c in sov.llm_sov.caveats)

    return f"""<section>
      <h2>Share of Voice</h2>
      <div class="grid-2">
        <div>
          <h3>SEO Share of Voice {_confidence_badge(sov.seo_sov.confidence_0_to_1)}</h3>
          <p style="font-size:0.82rem;color:var(--muted)">{_e(sov.seo_sov.method)}</p>
          <table style="margin:10px 0">{seo_bars}</table>
          <details><summary style="font-size:0.82rem">Keyword Basket ({len(sov.seo_sov.keyword_basket)})</summary>
            <div style="padding:8px;font-size:0.8rem">{seo_keywords}</div></details>
          <details><summary style="font-size:0.82rem">Caveats</summary>
            <ul style="font-size:0.8rem;padding:4px 18px">{seo_caveats}</ul></details>
        </div>
        <div>
          <h3>LLM Share of Voice {_confidence_badge(sov.llm_sov.confidence_0_to_1)}</h3>
          <p style="font-size:0.82rem;color:var(--muted)">{_e(sov.llm_sov.method)}</p>
          <table style="margin:10px 0">{llm_bars}</table>
          <details><summary style="font-size:0.82rem">Probe Queries ({len(sov.llm_sov.query_probes)})</summary>
            <ul style="font-size:0.8rem;padding:4px 18px">
              {"".join(f'<li>{_e(q)}</li>' for q in sov.llm_sov.query_probes)}</ul></details>
          <details><summary style="font-size:0.82rem">Caveats</summary>
            <ul style="font-size:0.8rem;padding:4px 18px">{llm_caveats}</ul></details>
        </div>
      </div>
    </section>"""


def _section_sources(brief: ClientBrief) -> str:
    src_rows = ""
    for s in brief.sources:
        url_link = f'<a href="{_e(s.url)}" target="_blank">{_e(s.url[:80])}</a>' if s.url else "—"
        src_rows += f"""<tr>
          <td><code>{_e(s.source_id)}</code></td>
          <td>{_pill(s.type)}</td>
          <td>{url_link}</td>
          <td>{_e(s.publisher)}</td>
          <td style="font-size:0.75rem">{_e(s.accessed_at[:19] if s.accessed_at else '—')}</td>
        </tr>"""

    ev_rows = ""
    for e in brief.evidence:
        ev_rows += f"""<tr>
          <td><code>{_e(e.evidence_id)}</code></td>
          <td><code>{_e(e.source_id)}</code></td>
          <td style="font-size:0.82rem"><em>&ldquo;{_e(e.snippet)}&rdquo;</em></td>
          <td style="font-size:0.82rem">{_e(e.note)}</td>
        </tr>"""

    return f"""<section id="evidence">
      <h2>Sources &amp; Evidence</h2>
      <details open>
        <summary>Sources ({len(brief.sources)})</summary>
        <table class="source-table">
          <tr><th>ID</th><th>Type</th><th>URL</th><th>Publisher</th><th>Accessed</th></tr>
          {src_rows}
        </table>
      </details>
      <details>
        <summary>Evidence Snippets ({len(brief.evidence)})</summary>
        <table class="source-table">
          <tr><th>ID</th><th>Source</th><th>Snippet</th><th>Note</th></tr>
          {ev_rows}
        </table>
      </details>
    </section>"""


def _footer(brief: ClientBrief) -> str:
    return f"""<div class="footer">
      ON24 Client Intelligence Brief &middot; Schema v{_e(brief.schema_version)} &middot;
      {len(brief.sources)} sources &middot; {len(brief.evidence)} evidence snippets &middot;
      Generated {_e(brief.generated_at[:19] if brief.generated_at else '—')} UTC
    </div>"""
