"""Anthropic API wrapper with research (web search), analysis, and probe modes."""

from __future__ import annotations

import json
import sys
import time
from dataclasses import dataclass, field

import anthropic

from . import config


# ---------------------------------------------------------------------------
# Data containers
# ---------------------------------------------------------------------------

@dataclass
class Citation:
    url: str = ""
    title: str = ""
    cited_text: str = ""


@dataclass
class ResearchResult:
    text: str = ""
    citations: list[Citation] = field(default_factory=list)
    search_count: int = 0


@dataclass
class UsageStats:
    input_tokens: int = 0
    output_tokens: int = 0
    search_requests: int = 0

    def __iadd__(self, other: UsageStats) -> UsageStats:
        self.input_tokens += other.input_tokens
        self.output_tokens += other.output_tokens
        self.search_requests += other.search_requests
        return self

    @property
    def estimated_cost_usd(self) -> float:
        """Rough cost estimate (blended sonnet/haiku)."""
        return (
            (self.input_tokens / 1_000_000) * 3.0
            + (self.output_tokens / 1_000_000) * 15.0
            + (self.search_requests / 1_000) * 10.0
        )


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class LLMClient:
    """Thin wrapper around the Anthropic Messages API."""

    def __init__(self) -> None:
        self._client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from env
        self.usage = UsageStats()

    # ------------------------------------------------------------------
    # Research mode: web_search enabled
    # ------------------------------------------------------------------

    def research(
        self,
        prompt: str,
        *,
        max_searches: int = 5,
        model: str | None = None,
        max_tokens: int | None = None,
    ) -> ResearchResult:
        """Send a prompt with the web_search tool enabled.

        Returns structured ResearchResult with text, citations, and search count.
        """
        model = model or config.MODEL_RESEARCH
        max_tokens = max_tokens or config.MAX_TOKENS_RESEARCH

        response = self._call_with_retry(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
            tools=[
                {
                    "type": config.WEB_SEARCH_TOOL_TYPE,
                    "name": "web_search",
                    "max_uses": max_searches,
                }
            ],
        )

        return self._parse_research_response(response)

    # ------------------------------------------------------------------
    # Analysis mode: no tools, pure synthesis
    # ------------------------------------------------------------------

    def analyze(
        self,
        prompt: str,
        *,
        model: str | None = None,
        max_tokens: int | None = None,
    ) -> str:
        """Send a synthesis prompt without tools. Returns text."""
        model = model or config.MODEL_ANALYSIS
        max_tokens = max_tokens or config.MAX_TOKENS_ANALYSIS

        response = self._call_with_retry(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )

        text_parts: list[str] = []
        for block in response.content:
            if block.type == "text":
                text_parts.append(block.text)

        self._track_usage(response)
        return "\n".join(text_parts)

    # ------------------------------------------------------------------
    # Analysis with JSON parsing
    # ------------------------------------------------------------------

    def analyze_and_parse(
        self,
        prompt: str,
        json_schema_hint: str,
        *,
        model: str | None = None,
        max_tokens: int | None = None,
    ) -> dict:
        """Analyze (no tools) and extract JSON. Retries with explicit JSON prompt on failure."""
        # First attempt: add a system-level JSON instruction to the original prompt
        json_prompt = (
            prompt + "\n\nIMPORTANT: You MUST respond with ONLY a valid JSON object. "
            "No markdown, no explanation, no preamble — just the raw JSON starting with { "
            "and ending with }."
        )
        text = self.analyze(json_prompt, model=model, max_tokens=max_tokens)

        try:
            return self.extract_json(text)
        except ValueError:
            pass

        # Retry: send the text back with explicit JSON extraction request
        print("    [json-retry] Converting analysis prose to JSON...", file=sys.stderr)
        # Truncate the analysis text to avoid exceeding context limits
        truncated = text[:12000] if len(text) > 12000 else text
        synthesis_prompt = (
            "Convert the analysis below into the exact JSON schema shown. "
            "Return ONLY the raw JSON object — no markdown fences, no explanation.\n\n"
            f"## Analysis:\n{truncated}\n\n"
            f"## Target JSON Schema (fill in all fields):\n{json_schema_hint}\n\n"
            "Rules:\n"
            "- Start your response with {{ and end with }}\n"
            "- Use empty string \"\" or empty array [] for missing data\n"
            "- Do NOT wrap in ```json``` blocks"
        )
        json_text = self.analyze(synthesis_prompt, max_tokens=config.MAX_TOKENS_ANALYSIS)

        try:
            return self.extract_json(json_text)
        except ValueError:
            print("    [json-retry] Fallback to empty structure", file=sys.stderr)
            return {}

    # ------------------------------------------------------------------
    # Probe mode: lightweight, haiku model, for LLM-SOV
    # ------------------------------------------------------------------

    def probe(
        self,
        prompt: str,
        *,
        model: str | None = None,
        max_tokens: int | None = None,
    ) -> str:
        """Lightweight call for SOV probes (haiku by default)."""
        model = model or config.MODEL_PROBE
        max_tokens = max_tokens or config.MAX_TOKENS_PROBE

        response = self._call_with_retry(
            model=model,
            max_tokens=max_tokens,
            messages=[{"role": "user", "content": prompt}],
        )

        text_parts: list[str] = []
        for block in response.content:
            if block.type == "text":
                text_parts.append(block.text)

        self._track_usage(response)
        return "\n".join(text_parts)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _call_with_retry(self, **kwargs) -> anthropic.types.Message:
        """Call the Messages API with exponential-backoff retries."""
        last_exc: Exception | None = None
        for attempt in range(1, config.MAX_RETRIES + 1):
            try:
                return self._client.messages.create(**kwargs)
            except anthropic.RateLimitError as exc:
                last_exc = exc
                delay = config.RETRY_BASE_DELAY_SEC * (2 ** (attempt - 1))
                print(
                    f"  [rate-limited] Retry {attempt}/{config.MAX_RETRIES} "
                    f"in {delay:.1f}s...",
                    file=sys.stderr,
                )
                time.sleep(delay)
            except anthropic.APIStatusError as exc:
                # Transient 5xx — retry; 4xx — fail fast
                if exc.status_code >= 500:
                    last_exc = exc
                    delay = config.RETRY_BASE_DELAY_SEC * (2 ** (attempt - 1))
                    print(
                        f"  [server error {exc.status_code}] Retry {attempt}/"
                        f"{config.MAX_RETRIES} in {delay:.1f}s...",
                        file=sys.stderr,
                    )
                    time.sleep(delay)
                else:
                    raise
        raise RuntimeError(
            f"API call failed after {config.MAX_RETRIES} retries"
        ) from last_exc

    def _parse_research_response(self, response: anthropic.types.Message) -> ResearchResult:
        """Extract text, citations, and search count from a web-search response."""
        text_parts: list[str] = []
        citations: list[Citation] = []
        search_count = 0

        for block in response.content:
            if block.type == "text":
                text_parts.append(block.text)
                # Extract inline citations if present
                if hasattr(block, "citations") and block.citations:
                    for cit in block.citations:
                        citations.append(
                            Citation(
                                url=getattr(cit, "url", ""),
                                title=getattr(cit, "title", ""),
                                cited_text=getattr(cit, "cited_text", ""),
                            )
                        )
            elif block.type == "server_tool_use" and getattr(block, "name", "") == "web_search":
                search_count += 1
            elif block.type == "web_search_tool_result":
                # Count search results for tracking
                if hasattr(block, "content"):
                    for result in block.content:
                        if hasattr(result, "url"):
                            citations.append(
                                Citation(
                                    url=result.url,
                                    title=getattr(result, "title", ""),
                                    cited_text="",
                                )
                            )

        self._track_usage(response, search_count)

        return ResearchResult(
            text="\n".join(text_parts),
            citations=citations,
            search_count=search_count,
        )

    def _track_usage(self, response: anthropic.types.Message, searches: int = 0) -> None:
        """Accumulate token and search usage."""
        usage = response.usage
        self.usage += UsageStats(
            input_tokens=usage.input_tokens,
            output_tokens=usage.output_tokens,
            search_requests=searches,
        )

    # ------------------------------------------------------------------
    # Two-phase: research + JSON synthesis
    # ------------------------------------------------------------------

    def research_and_parse(
        self,
        research_prompt: str,
        json_schema_hint: str,
        *,
        max_searches: int = 5,
    ) -> tuple[dict, ResearchResult]:
        """Two-phase approach: research with web search, then synthesize into JSON.

        Phase 1: Run the research prompt with web search enabled.
        Phase 2: Send the research findings to an analyze call that extracts JSON.

        Returns (parsed_json_dict, original_research_result).
        """
        # Phase 1: Research
        result = self.research(research_prompt, max_searches=max_searches)

        # Phase 2: Try direct JSON extraction first
        try:
            data = self.extract_json(result.text)
            return data, result
        except ValueError:
            pass

        # Phase 2 fallback: Ask the LLM to convert prose to JSON
        print("    [json-retry] Converting research prose to JSON...", file=sys.stderr)
        truncated = result.text[:12000] if len(result.text) > 12000 else result.text
        synthesis_prompt = (
            "Convert the research findings below into the exact JSON schema shown. "
            "Return ONLY the raw JSON object — no markdown fences, no explanation.\n\n"
            f"## Research Findings:\n{truncated}\n\n"
            f"## Target JSON Schema (fill in all fields):\n{json_schema_hint}\n\n"
            "Rules:\n"
            "- Start your response with { and end with }\n"
            "- Use empty string \"\" or empty array [] for missing data\n"
            "- Do NOT wrap in ```json``` blocks"
        )
        json_text = self.analyze(synthesis_prompt, max_tokens=config.MAX_TOKENS_ANALYSIS)

        try:
            data = self.extract_json(json_text)
            return data, result
        except ValueError:
            # Last resort: return minimal valid object
            print("    [json-retry] Fallback to empty structure", file=sys.stderr)
            return {}, result

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def extract_json(text: str) -> dict:
        """Extract the first JSON object from LLM response text.

        Handles responses that wrap JSON in ```json ... ``` blocks.
        """
        # Try direct parse first
        stripped = text.strip()
        if stripped.startswith("{"):
            try:
                return json.loads(stripped)
            except json.JSONDecodeError:
                pass

        # Try extracting from markdown code block — find ALL code blocks
        code_blocks: list[str] = []
        search_text = text
        while "```" in search_text:
            try:
                if "```json" in search_text:
                    start = search_text.index("```json") + 7
                else:
                    start = search_text.index("```") + 3
                # Skip to next line if immediately after ```
                if start < len(search_text) and search_text[start] == "\n":
                    start += 1
                end = search_text.index("```", start)
                block = search_text[start:end].strip()
                if block.startswith("{"):
                    code_blocks.append(block)
                search_text = search_text[end + 3:]
            except ValueError:
                break

        for block in code_blocks:
            try:
                return json.loads(block)
            except json.JSONDecodeError:
                continue

        # Last resort: find the largest balanced { ... } block
        candidates: list[tuple[int, str]] = []
        depth = 0
        start_idx = -1
        for i, ch in enumerate(text):
            if ch == "{":
                if depth == 0:
                    start_idx = i
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0 and start_idx != -1:
                    candidate = text[start_idx : i + 1]
                    candidates.append((len(candidate), candidate))
                    start_idx = -1

        # Try largest candidate first (most likely the complete JSON)
        for _, candidate in sorted(candidates, reverse=True):
            try:
                return json.loads(candidate)
            except json.JSONDecodeError:
                continue

        raise ValueError("No valid JSON object found in response")
