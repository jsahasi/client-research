"""Configuration constants for the research agent."""

# ---------------------------------------------------------------------------
# Model selection
# ---------------------------------------------------------------------------

MODEL_RESEARCH = "claude-sonnet-4-6"     # Web-search-enabled research calls
MODEL_ANALYSIS = "claude-sonnet-4-6"     # Synthesis / analysis (no tools)
MODEL_PROBE = "claude-haiku-4-5-20251001"  # Lightweight LLM-SOV probes

# ---------------------------------------------------------------------------
# API parameters
# ---------------------------------------------------------------------------

MAX_TOKENS_RESEARCH = 8192
MAX_TOKENS_ANALYSIS = 8192
MAX_TOKENS_PROBE = 1024

# Web search tool config
WEB_SEARCH_TOOL_TYPE = "web_search_20250305"

# Per-step search limits (max_uses for web_search tool)
SEARCH_LIMITS = {
    "entity_resolution": 5,
    "brand_voice": 8,
    "brand_design_fallback": 3,
    "competitors": 8,
    "strategic_initiatives": 8,
    "market_momentum": 8,
    "seo_sov": 5,       # per keyword batch
}

# ---------------------------------------------------------------------------
# Retry / rate-limit
# ---------------------------------------------------------------------------

MAX_RETRIES = 3
RETRY_BASE_DELAY_SEC = 2.0  # exponential backoff base

# ---------------------------------------------------------------------------
# SOV parameters
# ---------------------------------------------------------------------------

SEO_KEYWORD_COUNT_MIN = 15
SEO_KEYWORD_COUNT_MAX = 30
SEO_SERP_DEPTH = 10          # top N results per keyword
LLM_PROBE_COUNT = 20         # decision-style queries for LLM SOV

# Position weights for SEO: rank 1 → 10 pts, rank 10 → 1 pt
SEO_POSITION_WEIGHTS = {i: SEO_SERP_DEPTH + 1 - i for i in range(1, SEO_SERP_DEPTH + 1)}

# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

SCHEMA_VERSION = "1.0.0"
