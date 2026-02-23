"""Source and evidence tracking with deduplication and auto-ID assignment."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from .schema import Evidence, Source


class EvidenceTracker:
    """Accumulates sources and evidence snippets throughout the research pipeline."""

    def __init__(self) -> None:
        self._sources: dict[str, Source] = {}          # source_id → Source
        self._evidence: dict[str, Evidence] = {}       # evidence_id → Evidence
        self._url_index: dict[str, str] = {}           # url → source_id (dedup)
        self._source_counter: int = 0
        self._evidence_counter: int = 0

    # ------------------------------------------------------------------
    # Sources
    # ------------------------------------------------------------------

    def add_source(
        self,
        url: str,
        type: Literal[
            "website", "press", "sec", "review", "analyst", "job_posting", "news"
        ] = "website",
        publisher: str = "",
        accessed_at: str | None = None,
    ) -> str:
        """Register a source URL. Returns existing src_id if URL already tracked."""
        normalized = url.strip().rstrip("/")
        if normalized in self._url_index:
            return self._url_index[normalized]

        self._source_counter += 1
        src_id = f"src_{self._source_counter:03d}"
        ts = accessed_at or datetime.now(timezone.utc).isoformat()

        source = Source(
            source_id=src_id,
            url=url.strip(),
            type=type,
            publisher=publisher,
            accessed_at=ts,
        )
        self._sources[src_id] = source
        self._url_index[normalized] = src_id
        return src_id

    # ------------------------------------------------------------------
    # Evidence
    # ------------------------------------------------------------------

    def add_evidence(
        self,
        source_id: str,
        snippet: str,
        note: str = "",
        retrieved_at: str | None = None,
    ) -> str:
        """Add an evidence snippet linked to a source. Returns ev_id."""
        if source_id not in self._sources:
            raise ValueError(f"Unknown source_id: {source_id}")

        # Truncate snippet to ~25 words for compliance
        words = snippet.split()
        if len(words) > 25:
            snippet = " ".join(words[:25]) + "..."

        self._evidence_counter += 1
        ev_id = f"ev_{self._evidence_counter:03d}"
        ts = retrieved_at or datetime.now(timezone.utc).isoformat()

        evidence = Evidence(
            evidence_id=ev_id,
            source_id=source_id,
            snippet=snippet,
            note=note,
            retrieved_at=ts,
        )
        self._evidence[ev_id] = evidence
        return ev_id

    # ------------------------------------------------------------------
    # Convenience: add source + evidence in one call
    # ------------------------------------------------------------------

    def cite(
        self,
        url: str,
        snippet: str,
        source_type: Literal[
            "website", "press", "sec", "review", "analyst", "job_posting", "news"
        ] = "website",
        publisher: str = "",
        note: str = "",
    ) -> tuple[str, str]:
        """Register a source (deduped) and attach an evidence snippet.

        Returns (source_id, evidence_id).
        """
        src_id = self.add_source(url, type=source_type, publisher=publisher)
        ev_id = self.add_evidence(src_id, snippet, note=note)
        return src_id, ev_id

    # ------------------------------------------------------------------
    # Export
    # ------------------------------------------------------------------

    def get_sources(self) -> list[Source]:
        return list(self._sources.values())

    def get_evidence(self) -> list[Evidence]:
        return list(self._evidence.values())

    @property
    def source_count(self) -> int:
        return len(self._sources)

    @property
    def evidence_count(self) -> int:
        return len(self._evidence)
