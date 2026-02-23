"""Structured prompt templates for the 9-step research pipeline.

Every prompt instructs the LLM to:
1. Search for specific information using preferred sources
2. Return structured JSON matching the schema section
3. Include source URLs and evidence snippets (<=25 words each)
"""

# ---------------------------------------------------------------------------
# 1. Entity Resolution
# ---------------------------------------------------------------------------

ENTITY_RESOLUTION = """You are a corporate research analyst. Research the company "{company_name}"{domain_clause}.

Find and confirm these fields:
- Official legal company name
- Primary website domain
- Stock ticker symbol and exchange (if publicly traded; "" if private)
- Headquarters city and country
- Industry classification (e.g., "Cloud Data Platform", "Enterprise SaaS")
- Company description in 1-2 sentences
- Key product/service offerings (list the top 5-8)

Preferred sources: official company website (About page), SEC EDGAR filings, LinkedIn company page, Crunchbase, Bloomberg.

Return ONLY a JSON object with this structure (no other text):
```json
{{
  "name": "",
  "domain": "",
  "ticker": "",
  "headquarters": "",
  "industry": "",
  "description": "",
  "key_offerings": [],
  "sources": [
    {{"url": "", "type": "website|press|sec", "publisher": "", "snippet": ""}}
  ]
}}
```

Every field must have at least one source. Snippets must be <=25 words and quote the source verbatim where possible.
"""

# ---------------------------------------------------------------------------
# 2. Brand Voice
# ---------------------------------------------------------------------------

BRAND_VOICE = """You are a brand strategist. Analyze the brand voice of {company_name} ({domain}).

Visit and analyze these sections of their website:
- Homepage (hero messaging, value propositions)
- About / Company page (mission, vision, values)
- Solutions / Products pages (how they describe capabilities)
- Blog / Insights / Resources (content tone)
- Press / Newsroom (corporate communication style)
- Careers page (employer brand tone)

Produce a comprehensive Brand Voice Document with:

1. **summary**: 2-3 sentence summary of overall voice character
2. **tone_attributes**: 3-5 attributes (e.g., "authoritative", "innovative", "approachable") with weight 0-1 indicating prominence
3. **messaging_pillars**: 3-4 core themes they consistently emphasize, with proof points
4. **lexicon**: preferred_words (10-15 words they use frequently), words_to_avoid (5-10 they never use), taglines_observed
5. **style_rules**: do's (5+), don'ts (5+), and 3 example sentences written in their brand voice
6. **confidence**: score 0-1 with explanation

Return ONLY JSON:
```json
{{
  "summary": "",
  "tone_attributes": [
    {{"attribute": "", "weight_0_to_1": 0.0, "evidence": [{{"url": "", "snippet": ""}}]}}
  ],
  "messaging_pillars": [
    {{"pillar": "", "what_it_means": "", "proof_points": [], "evidence": [{{"url": "", "snippet": ""}}]}}
  ],
  "lexicon": {{
    "preferred_words": [],
    "words_to_avoid": [],
    "taglines_observed": []
  }},
  "style_rules": {{
    "do": [],
    "dont": [],
    "example_sentences_in_brand_voice": []
  }},
  "confidence": {{"score_0_to_1": 0.0, "notes": ""}}
}}
```

Ground every attribute and pillar in specific evidence from the website. Snippets <=25 words.
"""

# ---------------------------------------------------------------------------
# 3. Brand Design (LLM fallback — used when CSS extraction insufficient)
# ---------------------------------------------------------------------------

BRAND_DESIGN_FALLBACK = """You are a brand designer analyzing {company_name} ({domain}).

I need you to identify their brand colors and fonts. Search for:
1. Brand guidelines page or press/media kit
2. Their homepage styling
3. Any style guide or design system documentation

For colors, identify:
- Primary brand color (main background or logo color)
- Secondary color (complementary / supporting)
- Accent color (CTAs, highlights, interactive elements)

For fonts, identify:
- Primary font (body text)
- Secondary font (headings)

Return ONLY JSON:
```json
{{
  "colors": [
    {{"name": "primary|secondary|accent", "hex": "#XXXXXX", "source_method": "brand_guidelines|website_analysis|inferred", "evidence": {{"url": "", "snippet": ""}}}}
  ],
  "fonts": [
    {{"name": "", "type": "websafe|google|adobe|custom", "css_stack": "", "source_method": "", "evidence": {{"url": "", "snippet": ""}}}}
  ],
  "confidence_note": ""
}}
```

If you cannot find exact hex codes, provide your best estimate and set source_method to "inferred".
Snippets <=25 words.
"""

# ---------------------------------------------------------------------------
# 4. Competitors
# ---------------------------------------------------------------------------

COMPETITORS = """You are a competitive intelligence analyst researching {company_name} ({domain}) in the {industry} space.

Identify:

**A. Top 5 Competing Companies** (same market category):
- Who competes for the same buyer budget and mindshare?
- Sources: Gartner Magic Quadrant, Forrester Wave, G2 Grid, analyst reports, industry comparisons, the company's own "why us" / comparison pages.

**B. Top 5 Competing Products** (product-level alternatives):
- What specific products/services are direct substitutes?
- These may be from different companies or even open-source alternatives.

For each, explain WHY they compete and cite your source.

Return ONLY JSON:
```json
{{
  "competing_companies_top5": [
    {{"name": "", "why_competitor": "", "evidence": [{{"url": "", "snippet": ""}}], "confidence_0_to_1": 0.0}}
  ],
  "competing_products_top5": [
    {{"product": "", "vendor": "", "why_alternative": "", "evidence": [{{"url": "", "snippet": ""}}], "confidence_0_to_1": 0.0}}
  ]
}}
```

Snippets <=25 words. Distinguish company-level competition from product-level substitution clearly.
"""

# ---------------------------------------------------------------------------
# 5. SWOT Analysis
# ---------------------------------------------------------------------------

SWOT = """You are a strategic analyst. Based on the following research context about {company_name}, produce a SWOT analysis.

## Context from prior research:
{accumulated_context}

Create a SWOT matrix:

- **Strengths** (3-5): Internal advantages. Sources: product reviews, market position, customer testimonials, product breadth, technology differentiation.
- **Weaknesses** (3-5): Internal limitations. Sources: negative reviews, pricing complaints, feature gaps, hiring challenges, customer churn signals.
- **Opportunities** (3-5): External tailwinds. Sources: market growth trends, regulatory shifts favoring them, adjacent markets, partnership potential.
- **Threats** (3-5): External headwinds. Sources: competitor moves, regulatory risks, market saturation, technology disruption, economic factors.

EVERY bullet must cite at least one piece of evidence from the context above, or be explicitly marked as inference with a supporting rationale.

Return ONLY JSON:
```json
{{
  "strengths": [{{"point": "", "evidence_ids_or_rationale": "", "is_inference": false}}],
  "weaknesses": [{{"point": "", "evidence_ids_or_rationale": "", "is_inference": false}}],
  "opportunities": [{{"point": "", "evidence_ids_or_rationale": "", "is_inference": false}}],
  "threats": [{{"point": "", "evidence_ids_or_rationale": "", "is_inference": false}}],
  "confidence": {{"score_0_to_1": 0.0, "notes": ""}}
}}
```
"""

# ---------------------------------------------------------------------------
# 6. Strategic Initiatives
# ---------------------------------------------------------------------------

STRATEGIC_INITIATIVES = """You are a strategic research analyst. Find the top 3 strategic initiatives for {company_name} ({domain}) that their marketing team must support.

Search for:
- Recent press releases (last 12 months)
- Earnings call transcripts (if public)
- 10-K / Annual report / investor presentations
- CEO interviews and keynote talks
- Major job posting patterns (what roles are they hiring for in volume?)
- Product launches or major updates

For EACH of the top 3 initiatives, provide:
1. **initiative**: Short name (e.g., "AI-Powered Analytics Expansion")
2. **what**: What the initiative is about (2-3 sentences)
3. **why_now**: Why this is happening now (market trigger, competitive pressure, etc.)
4. **marketing_implications**: 3-5 specific ways marketing should support this
5. **time_horizon**: "0-6mo" | "6-18mo" | "18mo+"
6. **evidence**: Specific citations

Return ONLY JSON:
```json
{{
  "initiatives": [
    {{
      "initiative": "",
      "what": "",
      "why_now": "",
      "marketing_implications": [],
      "time_horizon": "0-6mo|6-18mo|18mo+",
      "evidence": [{{"url": "", "snippet": ""}}],
      "confidence_0_to_1": 0.0
    }}
  ]
}}
```

Snippets <=25 words. Prefer primary sources (company's own communications) over analyst speculation.
"""

# ---------------------------------------------------------------------------
# 7. Market Momentum & Headlines
# ---------------------------------------------------------------------------

MARKET_MOMENTUM = """You are a market analyst tracking {company_name} ({domain}).

Find important news and market signals from the last 6-12 months:

1. **summary**: 2-3 sentence assessment of their current market position and trajectory.

2. **signals**:
   - momentum_products: Products/lines showing growth (evidence: launch announcements, positive reviews, customer wins)
   - flagging_products: Products/lines losing traction (evidence: sunsets, reduced mentions, competitive losses)

3. **top_headlines** (0-5 maximum): Only include genuinely important headlines. For each:
   - title, date, outlet, URL
   - 2-3 sentence summary
   - signal classification: "momentum" | "risk" | "neutral"

Return ONLY JSON:
```json
{{
  "summary": "",
  "signals": {{
    "momentum_products": [{{"name": "", "why": "", "evidence": [{{"url": "", "snippet": ""}}]}}],
    "flagging_products": [{{"name": "", "why": "", "evidence": [{{"url": "", "snippet": ""}}]}}]
  }},
  "top_headlines_0_to_5": [
    {{"title": "", "date": "", "outlet": "", "url": "", "summary_2_to_3_sentences": "", "signal": "momentum|risk|neutral"}}
  ],
  "confidence": {{"score_0_to_1": 0.0, "notes": ""}}
}}
```

Snippets <=25 words. If fewer than 5 headlines are truly notable, include fewer — quality over quantity.
"""

# ---------------------------------------------------------------------------
# 8. Marketing Recommendations (ON24-aligned)
# ---------------------------------------------------------------------------

RECOMMENDATIONS = """You are an ON24 marketing strategist. Based on the following research about {company_name}, create an optimized marketing program plan.

## Research Context:
{accumulated_context}

{events_clause}

Design a comprehensive plan with:

### A. Persona Targets (2-4)
For each: persona title, pain points, content needs, funnel stages they map to.

### B. Recommended Programs (3-5)
For each program:
- program_name, objective, funnel_stage (awareness|consideration|decision|post-sale)
- formats: webinar, virtual_event, content_hub, landing_page, roundtable
- speaker_types: customer, executive, partner, industry_analyst, product
- topic_clusters (3-5 themes per program)
- cadence (e.g., "bi-weekly", "monthly", "quarterly series")
- repurposing_plan: how to extend each event's value (blogs, clips, FAQs, nurture emails)
- **on24_playbook**: Map to specific ON24 capabilities:
  - Segmentation: How to personalize CTAs/resources per persona and funnel stage
  - Engagement Hub / Target Pages: Always-on content centers, campaign landing pages
  - ACE / AI repurposing: Turn webinars into blogs, FAQs, nurture pages, video clips
  - CTAs and Resource Widgets: What to offer, when, to whom
  - Analytics Benchmarks: Target attendance rates, engagement time, conversion %

### C. Measurement Plan
- primary_kpis (3-5)
- secondary_kpis (3-5)
- recommended_benchmarks (e.g., "40%+ webinar attendance", "25min avg engagement")

Return ONLY JSON:
```json
{{
  "persona_targets": [
    {{"persona": "", "pain_points": [], "content_needs": [], "funnel_stages": []}}
  ],
  "recommended_programs": [
    {{
      "program_name": "",
      "objective": "",
      "funnel_stage": "",
      "formats": [],
      "speaker_types": [],
      "topic_clusters": [],
      "cadence": "",
      "repurposing_plan": [],
      "on24_playbook": [
        {{"capability": "", "how_to_use": "", "success_metric": ""}}
      ],
      "if_events_list_used": {{"used": false, "notes": ""}}
    }}
  ],
  "measurement_plan": {{
    "primary_kpis": [],
    "secondary_kpis": [],
    "recommended_benchmarks": []
  }},
  "confidence": {{"score_0_to_1": 0.0, "notes": ""}}
}}
```
"""

# ---------------------------------------------------------------------------
# 9a. SEO Share of Voice — Keyword Basket Generation
# ---------------------------------------------------------------------------

SEO_KEYWORD_BASKET = """You are an SEO analyst. For {company_name} in the {industry} space with key products: {products}.

Competitors include: {competitors}.

Generate a keyword basket of {keyword_count} search queries that a buyer would use when researching solutions in this category. Mix of:
- Category-level: "[industry] platform", "best [industry] tools"
- Product-level: "[product] pricing", "[product] review"
- Comparison: "[product] vs [competitor]", "[product] alternatives"
- Intent-based: "how to [use case]", "[pain point] solution"

Return ONLY a JSON array of strings:
```json
["keyword 1", "keyword 2", ...]
```
"""

# ---------------------------------------------------------------------------
# 9b. SEO SOV — SERP Analysis (per keyword batch)
# ---------------------------------------------------------------------------

SEO_SERP_ANALYSIS = """Search for the following queries and for each one, list the top 10 organic search results with their rank, URL, and domain:

Queries: {keywords}

For each query, return the top 10 results.

Return ONLY JSON:
```json
{{
  "serp_results": {{
    "query text": [
      {{"rank": 1, "url": "", "domain": ""}}
    ]
  }}
}}
```
"""

# ---------------------------------------------------------------------------
# 9c. LLM Share of Voice — Probe Queries
# ---------------------------------------------------------------------------

LLM_SOV_PROBE = """I'm evaluating solutions in the {industry} space. {query}

Please recommend specific companies and products, explaining the strengths of each. Be comprehensive and name all major players you're aware of.
"""

# ---------------------------------------------------------------------------
# Helper: build domain clause for entity resolution
# ---------------------------------------------------------------------------

def domain_clause(domain: str | None) -> str:
    if domain:
        return f" with website domain {domain}"
    return ". Find their official website domain"


def events_clause(events: list[dict] | None) -> str:
    if not events:
        return ""
    lines = ["## Known Events/Webinars (incorporate into recommendations):"]
    for e in events:
        lines.append(f"- {e.get('name', e.get('url', 'Unknown event'))} ({e.get('date', 'date TBD')})")
    lines.append(
        "\nUse these events to: build series extensions, identify topic patterns, "
        "suggest follow-up content, and note where ON24 ACE can repurpose recordings."
    )
    return "\n".join(lines)
