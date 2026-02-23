# ON24 Client Research Agent

## Project Purpose
CLI tool that produces ON24 Client Intelligence Briefs as strict JSON + HTML.
Automates a 9-step research pipeline using Claude API with web search.

## Architecture
```
run.py                          → CLI entry point (argparse)
client_research/
  schema.py                     → Pydantic v2 models (JSON schema v1.0.0)
  evidence.py                   → Source/evidence tracker with URL dedup
  config.py                     → Model IDs, search limits, constants
  llm_client.py                 → Anthropic SDK wrapper (research/analyze/probe)
  css_extractor.py              → 3-tier brand design extraction
  prompts.py                    → Prompt templates for 9 research steps
  orchestrator.py               → 9-step pipeline controller
  html_renderer.py              → Self-contained HTML report renderer
```

## Pipeline Steps
1. Entity Resolution → company{}
2. Brand Voice → brand_voice{}
3. Brand Design → brand_design{} (CSS vars → computed → LLM fallback)
4. Competitors → competition{}
5. SWOT → swot{}
6. Strategic Initiatives → strategic_initiatives_top3[]
7. Market Momentum → market_position_and_momentum{}
8. Marketing Recommendations → marketing_recommendations{} (ON24-aligned)
9. Share of Voice → share_of_voice{} (SEO + LLM)

## Key Patterns
- **Two-phase JSON extraction**: research_and_parse() does web search first, then retries with explicit JSON prompt if extraction fails
- **Defensive enum handling**: All Literal fields (funnel_stage, signal, time_horizon) are sanitized before Pydantic construction
- **Evidence discipline**: Every claim → source_id + evidence_id linkage via EvidenceTracker
- **Snowball context**: Each step's output feeds into later steps (SWOT uses competitor data, etc.)

## Models Used
- claude-sonnet-4-6 → research + analysis steps
- claude-haiku-4-5 → LLM SOV probes (20 queries)
- Web search: `web_search_20250305` server-side tool

## Cost
~$2-4 per brief (~50 web searches, ~700K tokens)

## Running
```bash
python run.py "CompanyName" --domain example.com --industry "Industry"
```
Outputs: `output/<company>_<timestamp>.json` + `.html`

## Conventions
- Schema changes go in schema.py first (contract-first)
- New research steps: add prompt in prompts.py, method in orchestrator.py
- All web-search steps must use research_and_parse() for resilient JSON extraction
- Literal enums must be sanitized in orchestrator before Pydantic model construction
