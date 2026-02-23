# ON24 Client Research Agent

Automated CLI tool that produces **Client Intelligence Briefs** for ON24 Customer Success. Given a company name, it runs a 9-step research pipeline and outputs a comprehensive JSON + HTML report.

## Features

- **9-step automated research**: Entity resolution, brand voice, brand design tokens, competitive landscape, SWOT, strategic initiatives, market momentum, ON24-aligned marketing recommendations, and share of voice (SEO + LLM)
- **Evidence-backed**: Every claim is grounded in sources with short evidence snippets (<=25 words)
- **Brand design extraction**: 3-tier approach — CSS variables, computed styles, LLM fallback
- **ON24 playbook mapping**: Recommendations include segmentation, CTAs, resource widgets, engagement hubs, ACE repurposing, and analytics benchmarks
- **Dual output**: Schema-validated JSON (v1.0.0) + self-contained styled HTML report

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Set your API key
cp .env.example .env
# Edit .env with your ANTHROPIC_API_KEY

# 3. Run
python run.py "Snowflake" --domain snowflake.com --industry "Cloud Data Platform"
```

## Usage

```
python run.py <company_name> [options]

Positional:
  company_name              Company to research (required)

Options:
  --domain DOMAIN           Website domain (auto-detected if omitted)
  --industry INDUSTRY       Industry classification (auto-detected if omitted)
  --geos GEOS               Comma-separated target geographies
  --products PRODUCTS       Comma-separated known products
  --events EVENTS           Path to JSON file with known events/webinars
  --constraints CONSTRAINTS Research constraints
  --output OUTPUT           Output directory (default: ./output)
```

### Examples

```bash
# Minimal (auto-detects domain, industry, products)
python run.py "Siemens"

# Full specification
python run.py "HubSpot" \
  --domain hubspot.com \
  --industry "Marketing Automation" \
  --products "Marketing Hub,Sales Hub,Service Hub" \
  --geos "NA,EMEA" \
  --events events.json

# Custom output directory
python run.py "Salesforce" --output ./briefs
```

## Output

Each run produces two files in the output directory:

| File | Description |
|------|-------------|
| `<company>_<timestamp>.json` | Schema-validated JSON (v1.0.0) |
| `<company>_<timestamp>.html` | Self-contained styled HTML report |

### JSON Schema Sections

| Section | Description |
|---------|-------------|
| `company` | Name, domain, ticker, HQ, industry, key offerings |
| `brand_voice` | Tone attributes, messaging pillars, lexicon, style rules |
| `brand_design` | Colors (hex), fonts, extraction method + confidence |
| `competition` | Top 5 companies + top 5 products with evidence |
| `swot` | Strengths, weaknesses, opportunities, threats |
| `strategic_initiatives_top3` | What, why now, marketing implications |
| `market_position_and_momentum` | Headlines, momentum/flagging products |
| `marketing_recommendations` | Personas, programs, ON24 playbook, KPIs |
| `share_of_voice` | SEO SOV (keyword basket) + LLM SOV (probe queries) |
| `sources` | Deduplicated source URLs with access timestamps |
| `evidence` | Short snippets (<=25 words) linked to sources |

## Architecture

```
run.py                        CLI entry point
client_research/
  schema.py                   Pydantic v2 models (full JSON schema)
  evidence.py                 Source/evidence tracker with URL dedup
  config.py                   Model IDs, search limits, constants
  llm_client.py               Anthropic SDK wrapper (3 modes)
  css_extractor.py            3-tier brand design extraction
  prompts.py                  Prompt templates for all 9 steps
  orchestrator.py             9-step pipeline controller
  html_renderer.py            Self-contained HTML report renderer
```

## Cost

Approximately **$2–4 per brief**:
- ~50 web searches ($0.50)
- ~700K input tokens + ~60K output tokens ($2–3)
- Uses `claude-sonnet-4-6` for research/analysis, `claude-haiku-4-5` for SOV probes

## Requirements

- Python 3.10+
- `ANTHROPIC_API_KEY` environment variable
- Dependencies: `anthropic`, `pydantic`, `requests`, `beautifulsoup4`, `cssutils`, `python-dotenv`
