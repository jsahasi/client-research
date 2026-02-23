"""Pydantic v2 models matching the Client Intelligence Brief JSON schema v1.0.0."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Shared / leaf types
# ---------------------------------------------------------------------------

class Confidence(BaseModel):
    score_0_to_1: float = Field(ge=0, le=1)
    notes: str = ""


# ---------------------------------------------------------------------------
# Company
# ---------------------------------------------------------------------------

class Company(BaseModel):
    name: str
    domain: str = ""
    ticker: str = ""
    headquarters: str = ""
    industry: str = ""
    description: str = ""
    key_offerings: list[str] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Brand Voice
# ---------------------------------------------------------------------------

class ToneAttribute(BaseModel):
    attribute: str
    weight_0_to_1: float = Field(ge=0, le=1)
    evidence_ids: list[str] = Field(default_factory=list)


class MessagingPillar(BaseModel):
    pillar: str
    what_it_means: str = ""
    proof_points: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)


class Lexicon(BaseModel):
    preferred_words: list[str] = Field(default_factory=list)
    words_to_avoid: list[str] = Field(default_factory=list)
    taglines_observed: list[str] = Field(default_factory=list)


class StyleRules(BaseModel):
    do: list[str] = Field(default_factory=list)
    dont: list[str] = Field(default_factory=list)
    example_sentences_in_brand_voice: list[str] = Field(default_factory=list)


class BrandVoice(BaseModel):
    summary: str = ""
    tone_attributes: list[ToneAttribute] = Field(default_factory=list)
    messaging_pillars: list[MessagingPillar] = Field(default_factory=list)
    lexicon: Lexicon = Field(default_factory=Lexicon)
    style_rules: StyleRules = Field(default_factory=StyleRules)
    confidence: Confidence = Field(default_factory=lambda: Confidence(score_0_to_1=0.0))


# ---------------------------------------------------------------------------
# Brand Design
# ---------------------------------------------------------------------------

class ColorToken(BaseModel):
    name: str = ""
    hex: str = ""
    source_method: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    confidence_0_to_1: float = Field(ge=0, le=1, default=0.0)


class FontToken(BaseModel):
    name: str = ""
    type: Literal["websafe", "google", "adobe", "custom"] = "custom"
    css_stack: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    confidence_0_to_1: float = Field(ge=0, le=1, default=0.0)


class BrandColors(BaseModel):
    primary_background: ColorToken = Field(default_factory=ColorToken)
    secondary_background: ColorToken = Field(default_factory=ColorToken)
    accent: ColorToken = Field(default_factory=ColorToken)


class BrandFonts(BaseModel):
    primary: FontToken = Field(default_factory=FontToken)
    secondary: FontToken = Field(default_factory=FontToken)


class BrandDesign(BaseModel):
    colors: BrandColors = Field(default_factory=BrandColors)
    fonts: BrandFonts = Field(default_factory=BrandFonts)


# ---------------------------------------------------------------------------
# Competition
# ---------------------------------------------------------------------------

class CompetingCompany(BaseModel):
    name: str
    why_competitor: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    confidence_0_to_1: float = Field(ge=0, le=1, default=0.0)


class CompetingProduct(BaseModel):
    product: str
    vendor: str = ""
    why_alternative: str = ""
    evidence_ids: list[str] = Field(default_factory=list)
    confidence_0_to_1: float = Field(ge=0, le=1, default=0.0)


class Competition(BaseModel):
    competing_companies_top5: list[CompetingCompany] = Field(default_factory=list)
    competing_products_top5: list[CompetingProduct] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# SWOT
# ---------------------------------------------------------------------------

class SWOTItem(BaseModel):
    point: str
    evidence_ids: list[str] = Field(default_factory=list)
    is_inference: bool = False


class SWOT(BaseModel):
    strengths: list[SWOTItem] = Field(default_factory=list)
    weaknesses: list[SWOTItem] = Field(default_factory=list)
    opportunities: list[SWOTItem] = Field(default_factory=list)
    threats: list[SWOTItem] = Field(default_factory=list)
    confidence: Confidence = Field(default_factory=lambda: Confidence(score_0_to_1=0.0))


# ---------------------------------------------------------------------------
# Strategic Initiatives
# ---------------------------------------------------------------------------

class StrategicInitiative(BaseModel):
    initiative: str
    what: str = ""
    why_now: str = ""
    marketing_implications: list[str] = Field(default_factory=list)
    time_horizon: Literal["0-6mo", "6-18mo", "18mo+"] = "6-18mo"
    evidence_ids: list[str] = Field(default_factory=list)
    confidence_0_to_1: float = Field(ge=0, le=1, default=0.0)


# ---------------------------------------------------------------------------
# Market Position & Momentum
# ---------------------------------------------------------------------------

class MomentumProduct(BaseModel):
    name: str
    why: str = ""
    evidence_ids: list[str] = Field(default_factory=list)


class MarketSignals(BaseModel):
    momentum_products: list[MomentumProduct] = Field(default_factory=list)
    flagging_products: list[MomentumProduct] = Field(default_factory=list)


class Headline(BaseModel):
    title: str
    date: str = ""
    outlet: str = ""
    url: str = ""
    summary_2_to_3_sentences: str = ""
    signal: Literal["momentum", "risk", "neutral"] = "neutral"


class MarketPositionAndMomentum(BaseModel):
    summary: str = ""
    signals: MarketSignals = Field(default_factory=MarketSignals)
    top_headlines_0_to_5: list[Headline] = Field(default_factory=list)
    confidence: Confidence = Field(default_factory=lambda: Confidence(score_0_to_1=0.0))


# ---------------------------------------------------------------------------
# Marketing Recommendations
# ---------------------------------------------------------------------------

class Persona(BaseModel):
    persona: str
    pain_points: list[str] = Field(default_factory=list)
    content_needs: list[str] = Field(default_factory=list)
    funnel_stages: list[Literal["awareness", "consideration", "decision", "post-sale"]] = Field(
        default_factory=list
    )


class ON24Playbook(BaseModel):
    capability: str
    how_to_use: str = ""
    success_metric: str = ""


class EventsListUsage(BaseModel):
    used: bool = False
    notes: str = ""


class RecommendedProgram(BaseModel):
    program_name: str
    objective: str = ""
    funnel_stage: Literal["awareness", "consideration", "decision", "post-sale"] = "awareness"
    formats: list[str] = Field(default_factory=list)
    speaker_types: list[str] = Field(default_factory=list)
    topic_clusters: list[str] = Field(default_factory=list)
    cadence: str = ""
    repurposing_plan: list[str] = Field(default_factory=list)
    on24_playbook: list[ON24Playbook] = Field(default_factory=list)
    if_events_list_used: EventsListUsage = Field(default_factory=EventsListUsage)


class MeasurementPlan(BaseModel):
    primary_kpis: list[str] = Field(default_factory=list)
    secondary_kpis: list[str] = Field(default_factory=list)
    recommended_benchmarks: list[str] = Field(default_factory=list)


class MarketingRecommendations(BaseModel):
    persona_targets: list[Persona] = Field(default_factory=list)
    recommended_programs: list[RecommendedProgram] = Field(default_factory=list)
    measurement_plan: MeasurementPlan = Field(default_factory=MeasurementPlan)
    confidence: Confidence = Field(default_factory=lambda: Confidence(score_0_to_1=0.0))


# ---------------------------------------------------------------------------
# Share of Voice
# ---------------------------------------------------------------------------

class SOVResult(BaseModel):
    entity: str
    share_percent: float = 0.0
    rank: int = 0


class SEOSOV(BaseModel):
    method: str = ""
    time_window: str = ""
    keyword_basket: list[str] = Field(default_factory=list)
    competitors_included: list[str] = Field(default_factory=list)
    results: list[SOVResult] = Field(default_factory=list)
    confidence_0_to_1: float = Field(ge=0, le=1, default=0.0)
    caveats: list[str] = Field(default_factory=list)


class LLMSOV(BaseModel):
    method: str = ""
    time_window: str = ""
    query_probes: list[str] = Field(default_factory=list)
    models_or_proxies: list[str] = Field(default_factory=list)
    results: list[SOVResult] = Field(default_factory=list)
    confidence_0_to_1: float = Field(ge=0, le=1, default=0.0)
    caveats: list[str] = Field(default_factory=list)


class ShareOfVoice(BaseModel):
    seo_sov: SEOSOV = Field(default_factory=SEOSOV)
    llm_sov: LLMSOV = Field(default_factory=LLMSOV)


# ---------------------------------------------------------------------------
# Sources & Evidence
# ---------------------------------------------------------------------------

class Source(BaseModel):
    source_id: str
    url: str = ""
    type: Literal[
        "website", "press", "sec", "review", "analyst", "job_posting", "news"
    ] = "website"
    publisher: str = ""
    accessed_at: str = ""


class Evidence(BaseModel):
    evidence_id: str
    source_id: str
    snippet: str = ""
    note: str = ""
    retrieved_at: str = ""


# ---------------------------------------------------------------------------
# Top-level Brief
# ---------------------------------------------------------------------------

class ClientBrief(BaseModel):
    schema_version: str = "1.0.0"
    generated_at: str = ""
    company: Company = Field(default_factory=lambda: Company(name=""))
    brand_voice: BrandVoice = Field(default_factory=BrandVoice)
    brand_design: BrandDesign = Field(default_factory=BrandDesign)
    competition: Competition = Field(default_factory=Competition)
    swot: SWOT = Field(default_factory=SWOT)
    strategic_initiatives_top3: list[StrategicInitiative] = Field(default_factory=list)
    market_position_and_momentum: MarketPositionAndMomentum = Field(
        default_factory=MarketPositionAndMomentum
    )
    marketing_recommendations: MarketingRecommendations = Field(
        default_factory=MarketingRecommendations
    )
    share_of_voice: ShareOfVoice = Field(default_factory=ShareOfVoice)
    sources: list[Source] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)

    def to_json(self, indent: int = 2) -> str:
        """Serialize to schema-conformant JSON string."""
        return self.model_dump_json(indent=indent)
