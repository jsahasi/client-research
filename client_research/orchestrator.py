"""9-step research pipeline orchestrator."""

from __future__ import annotations

import json
import sys
from collections import Counter
from datetime import datetime, timezone

from . import config, prompts
from .css_extractor import CSSExtractor
from .evidence import EvidenceTracker
from .llm_client import LLMClient
from .schema import (
    BrandColors,
    BrandDesign,
    BrandFonts,
    BrandVoice,
    ClientBrief,
    ColorToken,
    Company,
    Competition,
    CompetingCompany,
    CompetingProduct,
    Confidence,
    EventsListUsage,
    FontToken,
    Headline,
    Lexicon,
    LLMSOV,
    MarketingRecommendations,
    MarketPositionAndMomentum,
    MarketSignals,
    MeasurementPlan,
    MessagingPillar,
    MomentumProduct,
    ON24Playbook,
    Persona,
    RecommendedProgram,
    SEOSOV,
    ShareOfVoice,
    SOVResult,
    StrategicInitiative,
    StyleRules,
    SWOT,
    SWOTItem,
    ToneAttribute,
)


def _log(step: int, label: str, detail: str = "") -> None:
    extra = f" — {detail}" if detail else ""
    print(f"  [{step}/9] {label}{extra}", file=sys.stderr)


class Orchestrator:
    """Run the full 9-step research pipeline and produce a ClientBrief."""

    def __init__(
        self,
        company_name: str,
        domain: str = "",
        industry: str = "",
        target_geos: list[str] | None = None,
        known_products: list[str] | None = None,
        events_list: list[dict] | None = None,
        constraints: str = "",
    ) -> None:
        self.company_name = company_name
        self.domain = domain
        self.industry = industry
        self.target_geos = target_geos or []
        self.known_products = known_products or []
        self.events_list = events_list
        self.constraints = constraints

        self.llm = LLMClient()
        self.tracker = EvidenceTracker()

        # Accumulator for snowball context passed to later steps
        self._context_parts: list[str] = []

    # ==================================================================
    # Public entry point
    # ==================================================================

    def run(self) -> ClientBrief:
        """Execute all 9 steps and return a validated ClientBrief."""
        print(f"\n{'='*60}", file=sys.stderr)
        print(f"  ON24 Client Intelligence Brief: {self.company_name}", file=sys.stderr)
        print(f"{'='*60}\n", file=sys.stderr)

        company = self._step1_entity_resolution()
        brand_voice = self._step2_brand_voice()
        brand_design = self._step3_brand_design()
        competition = self._step4_competitors()
        swot = self._step5_swot()
        initiatives = self._step6_strategic_initiatives()
        momentum = self._step7_market_momentum()
        recommendations = self._step8_recommendations()
        sov = self._step9_share_of_voice(competition)

        brief = ClientBrief(
            schema_version=config.SCHEMA_VERSION,
            generated_at=datetime.now(timezone.utc).isoformat(),
            company=company,
            brand_voice=brand_voice,
            brand_design=brand_design,
            competition=competition,
            swot=swot,
            strategic_initiatives_top3=initiatives,
            market_position_and_momentum=momentum,
            marketing_recommendations=recommendations,
            share_of_voice=sov,
            sources=self.tracker.get_sources(),
            evidence=self.tracker.get_evidence(),
        )

        self._print_summary()
        return brief

    # ==================================================================
    # Step 1: Entity Resolution
    # ==================================================================

    def _step1_entity_resolution(self) -> Company:
        _log(1, "Entity Resolution")
        prompt = prompts.ENTITY_RESOLUTION.format(
            company_name=self.company_name,
            domain_clause=prompts.domain_clause(self.domain),
        )
        json_hint = '{"name":"","domain":"","ticker":"","headquarters":"","industry":"","description":"","key_offerings":[],"sources":[{"url":"","type":"","publisher":"","snippet":""}]}'
        data, result = self.llm.research_and_parse(
            prompt, json_hint,
            max_searches=config.SEARCH_LIMITS["entity_resolution"],
        )

        # Register sources & evidence
        ev_ids: list[str] = []
        for src in data.get("sources", []):
            _, ev_id = self.tracker.cite(
                url=src.get("url", ""),
                snippet=src.get("snippet", ""),
                source_type=src.get("type", "website"),
                publisher=src.get("publisher", ""),
            )
            ev_ids.append(ev_id)

        # Also register web search citations
        for cit in result.citations:
            if cit.url:
                self.tracker.add_source(cit.url, type="website", publisher=cit.title)

        # Update domain/industry from findings if not provided
        if not self.domain:
            self.domain = data.get("domain", "")
        if not self.industry:
            self.industry = data.get("industry", "")
        if not self.known_products:
            self.known_products = data.get("key_offerings", [])[:5]

        company = Company(
            name=data.get("name", self.company_name),
            domain=data.get("domain", self.domain),
            ticker=data.get("ticker", ""),
            headquarters=data.get("headquarters", ""),
            industry=data.get("industry", self.industry),
            description=data.get("description", ""),
            key_offerings=data.get("key_offerings", []),
        )

        self._add_context(f"Company: {company.name} ({company.domain}), "
                          f"Industry: {company.industry}, "
                          f"Products: {', '.join(company.key_offerings[:5])}")
        _log(1, "Entity Resolution", f"Confirmed: {company.name}")
        return company

    # ==================================================================
    # Step 2: Brand Voice
    # ==================================================================

    def _step2_brand_voice(self) -> BrandVoice:
        _log(2, "Brand Voice")
        prompt = prompts.BRAND_VOICE.format(
            company_name=self.company_name,
            domain=self.domain,
        )
        json_hint = '{"summary":"","tone_attributes":[{"attribute":"","weight_0_to_1":0.0,"evidence":[{"url":"","snippet":""}]}],"messaging_pillars":[{"pillar":"","what_it_means":"","proof_points":[],"evidence":[{"url":"","snippet":""}]}],"lexicon":{"preferred_words":[],"words_to_avoid":[],"taglines_observed":[]},"style_rules":{"do":[],"dont":[],"example_sentences_in_brand_voice":[]},"confidence":{"score_0_to_1":0.0,"notes":""}}'
        data, result = self.llm.research_and_parse(
            prompt, json_hint,
            max_searches=config.SEARCH_LIMITS["brand_voice"],
        )

        # Process tone attributes
        tone_attrs: list[ToneAttribute] = []
        for ta in data.get("tone_attributes", []):
            ev_ids = self._register_evidence_list(ta.get("evidence", []))
            tone_attrs.append(ToneAttribute(
                attribute=ta.get("attribute", ""),
                weight_0_to_1=ta.get("weight_0_to_1", 0.0),
                evidence_ids=ev_ids,
            ))

        # Process messaging pillars
        pillars: list[MessagingPillar] = []
        for mp in data.get("messaging_pillars", []):
            ev_ids = self._register_evidence_list(mp.get("evidence", []))
            pillars.append(MessagingPillar(
                pillar=mp.get("pillar", ""),
                what_it_means=mp.get("what_it_means", ""),
                proof_points=mp.get("proof_points", []),
                evidence_ids=ev_ids,
            ))

        lexicon_data = data.get("lexicon", {})
        style_data = data.get("style_rules", {})
        conf_data = data.get("confidence", {})

        voice = BrandVoice(
            summary=data.get("summary", ""),
            tone_attributes=tone_attrs,
            messaging_pillars=pillars,
            lexicon=Lexicon(
                preferred_words=lexicon_data.get("preferred_words", []),
                words_to_avoid=lexicon_data.get("words_to_avoid", []),
                taglines_observed=lexicon_data.get("taglines_observed", []),
            ),
            style_rules=StyleRules(
                do=style_data.get("do", []),
                dont=style_data.get("dont", []),
                example_sentences_in_brand_voice=style_data.get(
                    "example_sentences_in_brand_voice", []
                ),
            ),
            confidence=Confidence(
                score_0_to_1=conf_data.get("score_0_to_1", 0.5),
                notes=conf_data.get("notes", ""),
            ),
        )

        self._add_context(f"Brand Voice: {voice.summary[:200]}")
        _log(2, "Brand Voice", f"{len(tone_attrs)} attributes, {len(pillars)} pillars")
        return voice

    # ==================================================================
    # Step 3: Brand Design
    # ==================================================================

    def _step3_brand_design(self) -> BrandDesign:
        _log(3, "Brand Design (CSS extraction)")

        colors = BrandColors()
        fonts = BrandFonts()

        if self.domain:
            extractor = CSSExtractor(self.domain)
            tokens = extractor.extract()

            # Map extracted colors to schema slots
            role_map = {"primary": None, "secondary": None, "accent": None}
            for c in tokens.colors:
                role = c.name.lower()
                if "primary" in role or "brand" in role or "main" in role:
                    role_map["primary"] = role_map["primary"] or c
                elif "secondary" in role:
                    role_map["secondary"] = role_map["secondary"] or c
                elif "accent" in role or "cta" in role:
                    role_map["accent"] = role_map["accent"] or c

            # Fill any unfilled slots with remaining colors
            remaining = [c for c in tokens.colors if c not in role_map.values()]
            for key in role_map:
                if role_map[key] is None and remaining:
                    role_map[key] = remaining.pop(0)

            for key, c in role_map.items():
                if c is None:
                    continue
                _, ev_id = self.tracker.cite(
                    url=self.domain,
                    snippet=c.evidence_snippet[:60],
                    source_type="website",
                )
                token = ColorToken(
                    name=key,
                    hex=c.hex,
                    source_method=c.source_method,
                    evidence_ids=[ev_id],
                    confidence_0_to_1=c.confidence,
                )
                if key == "primary":
                    colors.primary_background = token
                elif key == "secondary":
                    colors.secondary_background = token
                elif key == "accent":
                    colors.accent = token

            # Map fonts
            if tokens.fonts:
                f0 = tokens.fonts[0]
                _, ev_id = self.tracker.cite(
                    url=self.domain,
                    snippet=f0.evidence_snippet[:60],
                    source_type="website",
                )
                fonts.primary = FontToken(
                    name=f0.name,
                    type=f0.type,
                    css_stack=f0.css_stack,
                    evidence_ids=[ev_id],
                    confidence_0_to_1=f0.confidence,
                )
            if len(tokens.fonts) > 1:
                f1 = tokens.fonts[1]
                _, ev_id = self.tracker.cite(
                    url=self.domain,
                    snippet=f1.evidence_snippet[:60],
                    source_type="website",
                )
                fonts.secondary = FontToken(
                    name=f1.name,
                    type=f1.type,
                    css_stack=f1.css_stack,
                    evidence_ids=[ev_id],
                    confidence_0_to_1=f1.confidence,
                )

            extracted_count = sum(1 for k in role_map.values() if k is not None)
            _log(3, "Brand Design", f"CSS: {extracted_count} colors, {len(tokens.fonts)} fonts")

            # Tier 3: LLM fallback if we didn't get enough colors
            if extracted_count < 2:
                _log(3, "Brand Design", "Falling back to LLM extraction...")
                colors, fonts = self._brand_design_llm_fallback(colors, fonts)
        else:
            _log(3, "Brand Design", "No domain — using LLM fallback")
            colors, fonts = self._brand_design_llm_fallback(colors, fonts)

        design = BrandDesign(colors=colors, fonts=fonts)
        self._add_context(
            f"Brand Colors: primary={colors.primary_background.hex}, "
            f"secondary={colors.secondary_background.hex}, "
            f"accent={colors.accent.hex}"
        )
        return design

    def _brand_design_llm_fallback(
        self, colors: BrandColors, fonts: BrandFonts
    ) -> tuple[BrandColors, BrandFonts]:
        """Tier 3: Ask the LLM to identify brand colors/fonts."""
        prompt = prompts.BRAND_DESIGN_FALLBACK.format(
            company_name=self.company_name,
            domain=self.domain or "unknown",
        )
        json_hint = '{"colors":[{"name":"primary","hex":"#000000","source_method":"inferred","evidence":{"url":"","snippet":""}}],"fonts":[{"name":"","type":"custom","css_stack":"","source_method":"","evidence":{"url":"","snippet":""}}],"confidence_note":""}'
        data, result = self.llm.research_and_parse(
            prompt, json_hint,
            max_searches=config.SEARCH_LIMITS.get("brand_design_fallback", 3),
        )
        if not data:
            return colors, fonts

        for c in data.get("colors", []):
            ev = c.get("evidence", {})
            ev_ids: list[str] = []
            if ev.get("url"):
                _, ev_id = self.tracker.cite(
                    url=ev["url"],
                    snippet=ev.get("snippet", "LLM-inferred color"),
                    source_type="website",
                )
                ev_ids.append(ev_id)

            token = ColorToken(
                name=c.get("name", ""),
                hex=c.get("hex", ""),
                source_method=c.get("source_method", "inferred"),
                evidence_ids=ev_ids,
                confidence_0_to_1=0.3,  # low confidence for LLM fallback
            )
            role = c.get("name", "").lower()
            if "primary" in role and not colors.primary_background.hex:
                colors.primary_background = token
            elif "secondary" in role and not colors.secondary_background.hex:
                colors.secondary_background = token
            elif "accent" in role and not colors.accent.hex:
                colors.accent = token

        for f in data.get("fonts", []):
            ev = f.get("evidence", {})
            ev_ids = []
            if ev.get("url"):
                _, ev_id = self.tracker.cite(
                    url=ev["url"],
                    snippet=ev.get("snippet", "LLM-inferred font"),
                    source_type="website",
                )
                ev_ids.append(ev_id)

            token = FontToken(
                name=f.get("name", ""),
                type=f.get("type", "custom"),
                css_stack=f.get("css_stack", ""),
                evidence_ids=ev_ids,
                confidence_0_to_1=0.3,
            )
            if not fonts.primary.name:
                fonts.primary = token
            elif not fonts.secondary.name:
                fonts.secondary = token

        return colors, fonts

    # ==================================================================
    # Step 4: Competitors
    # ==================================================================

    def _step4_competitors(self) -> Competition:
        _log(4, "Competitive Analysis")
        prompt = prompts.COMPETITORS.format(
            company_name=self.company_name,
            domain=self.domain,
            industry=self.industry or "their industry",
        )
        json_hint = '{"competing_companies_top5":[{"name":"","why_competitor":"","evidence":[{"url":"","snippet":""}],"confidence_0_to_1":0.0}],"competing_products_top5":[{"product":"","vendor":"","why_alternative":"","evidence":[{"url":"","snippet":""}],"confidence_0_to_1":0.0}]}'
        data, result = self.llm.research_and_parse(
            prompt, json_hint,
            max_searches=config.SEARCH_LIMITS["competitors"],
        )

        companies: list[CompetingCompany] = []
        for cc in data.get("competing_companies_top5", []):
            ev_ids = self._register_evidence_list(cc.get("evidence", []))
            companies.append(CompetingCompany(
                name=cc.get("name", ""),
                why_competitor=cc.get("why_competitor", ""),
                evidence_ids=ev_ids,
                confidence_0_to_1=cc.get("confidence_0_to_1", 0.5),
            ))

        products: list[CompetingProduct] = []
        for cp in data.get("competing_products_top5", []):
            ev_ids = self._register_evidence_list(cp.get("evidence", []))
            products.append(CompetingProduct(
                product=cp.get("product", ""),
                vendor=cp.get("vendor", ""),
                why_alternative=cp.get("why_alternative", ""),
                evidence_ids=ev_ids,
                confidence_0_to_1=cp.get("confidence_0_to_1", 0.5),
            ))

        comp = Competition(
            competing_companies_top5=companies[:5],
            competing_products_top5=products[:5],
        )

        competitor_names = [c.name for c in companies[:5]]
        self._add_context(f"Competitors: {', '.join(competitor_names)}")
        _log(4, "Competitive Analysis", f"{len(companies)} companies, {len(products)} products")
        return comp

    # ==================================================================
    # Step 5: SWOT
    # ==================================================================

    def _step5_swot(self) -> SWOT:
        _log(5, "SWOT Analysis")
        prompt = prompts.SWOT.format(
            company_name=self.company_name,
            accumulated_context=self._get_context(),
        )
        json_hint = '{"strengths":[{"point":"","evidence_ids_or_rationale":"","is_inference":false}],"weaknesses":[],"opportunities":[],"threats":[],"confidence":{"score_0_to_1":0.0,"notes":""}}'
        data = self.llm.analyze_and_parse(prompt, json_hint)

        def parse_items(key: str) -> list[SWOTItem]:
            items: list[SWOTItem] = []
            for item in data.get(key, []):
                items.append(SWOTItem(
                    point=item.get("point", ""),
                    evidence_ids=[],  # SWOT is synthesis — no new sources
                    is_inference=item.get("is_inference", False),
                ))
            return items

        conf_data = data.get("confidence", {})
        swot = SWOT(
            strengths=parse_items("strengths"),
            weaknesses=parse_items("weaknesses"),
            opportunities=parse_items("opportunities"),
            threats=parse_items("threats"),
            confidence=Confidence(
                score_0_to_1=conf_data.get("score_0_to_1", 0.5),
                notes=conf_data.get("notes", ""),
            ),
        )

        _log(5, "SWOT Analysis",
             f"S:{len(swot.strengths)} W:{len(swot.weaknesses)} "
             f"O:{len(swot.opportunities)} T:{len(swot.threats)}")
        return swot

    # ==================================================================
    # Step 6: Strategic Initiatives
    # ==================================================================

    def _step6_strategic_initiatives(self) -> list[StrategicInitiative]:
        _log(6, "Strategic Initiatives")
        prompt = prompts.STRATEGIC_INITIATIVES.format(
            company_name=self.company_name,
            domain=self.domain,
        )
        json_hint = '{"initiatives":[{"initiative":"","what":"","why_now":"","marketing_implications":[],"time_horizon":"6-18mo","evidence":[{"url":"","snippet":""}],"confidence_0_to_1":0.0}]}'
        data, result = self.llm.research_and_parse(
            prompt, json_hint,
            max_searches=config.SEARCH_LIMITS["strategic_initiatives"],
        )

        initiatives: list[StrategicInitiative] = []
        _valid_horizons = {"0-6mo", "6-18mo", "18mo+"}
        for init in data.get("initiatives", []):
            ev_ids = self._register_evidence_list(init.get("evidence", []))
            raw_horizon = init.get("time_horizon", "6-18mo")
            initiatives.append(StrategicInitiative(
                initiative=init.get("initiative", ""),
                what=init.get("what", ""),
                why_now=init.get("why_now", ""),
                marketing_implications=init.get("marketing_implications", []),
                time_horizon=raw_horizon if raw_horizon in _valid_horizons else "6-18mo",
                evidence_ids=ev_ids,
                confidence_0_to_1=init.get("confidence_0_to_1", 0.5),
            ))

        self._add_context(
            "Strategic Initiatives: " +
            "; ".join(i.initiative for i in initiatives[:3])
        )
        _log(6, "Strategic Initiatives", f"Found {len(initiatives)} initiatives")
        return initiatives[:3]

    # ==================================================================
    # Step 7: Market Momentum
    # ==================================================================

    def _step7_market_momentum(self) -> MarketPositionAndMomentum:
        _log(7, "Market Momentum")
        prompt = prompts.MARKET_MOMENTUM.format(
            company_name=self.company_name,
            domain=self.domain,
        )
        json_hint = '{"summary":"","signals":{"momentum_products":[{"name":"","why":"","evidence":[{"url":"","snippet":""}]}],"flagging_products":[]},"top_headlines_0_to_5":[{"title":"","date":"","outlet":"","url":"","summary_2_to_3_sentences":"","signal":"momentum"}],"confidence":{"score_0_to_1":0.0,"notes":""}}'
        data, result = self.llm.research_and_parse(
            prompt, json_hint,
            max_searches=config.SEARCH_LIMITS["market_momentum"],
        )

        signals_data = data.get("signals", {})

        momentum_prods: list[MomentumProduct] = []
        for mp in signals_data.get("momentum_products", []):
            ev_ids = self._register_evidence_list(mp.get("evidence", []))
            momentum_prods.append(MomentumProduct(
                name=mp.get("name", ""),
                why=mp.get("why", ""),
                evidence_ids=ev_ids,
            ))

        flagging_prods: list[MomentumProduct] = []
        for fp in signals_data.get("flagging_products", []):
            ev_ids = self._register_evidence_list(fp.get("evidence", []))
            flagging_prods.append(MomentumProduct(
                name=fp.get("name", ""),
                why=fp.get("why", ""),
                evidence_ids=ev_ids,
            ))

        _valid_signals = {"momentum", "risk", "neutral"}
        headlines: list[Headline] = []
        for hl in data.get("top_headlines_0_to_5", [])[:5]:
            if hl.get("url"):
                self.tracker.add_source(
                    hl["url"], type="news", publisher=hl.get("outlet", "")
                )
            raw_signal = hl.get("signal", "neutral")
            headlines.append(Headline(
                title=hl.get("title", ""),
                date=hl.get("date", ""),
                outlet=hl.get("outlet", ""),
                url=hl.get("url", ""),
                summary_2_to_3_sentences=hl.get("summary_2_to_3_sentences", ""),
                signal=raw_signal if raw_signal in _valid_signals else "neutral",
            ))

        conf_data = data.get("confidence", {})
        momentum = MarketPositionAndMomentum(
            summary=data.get("summary", ""),
            signals=MarketSignals(
                momentum_products=momentum_prods,
                flagging_products=flagging_prods,
            ),
            top_headlines_0_to_5=headlines,
            confidence=Confidence(
                score_0_to_1=conf_data.get("score_0_to_1", 0.5),
                notes=conf_data.get("notes", ""),
            ),
        )

        self._add_context(f"Market Momentum: {momentum.summary[:200]}")
        _log(7, "Market Momentum", f"{len(headlines)} headlines")
        return momentum

    # ==================================================================
    # Step 8: Marketing Recommendations (ON24-aligned)
    # ==================================================================

    def _step8_recommendations(self) -> MarketingRecommendations:
        _log(8, "Marketing Recommendations")
        prompt = prompts.RECOMMENDATIONS.format(
            company_name=self.company_name,
            accumulated_context=self._get_context(),
            events_clause=prompts.events_clause(self.events_list),
        )
        json_hint = '{"persona_targets":[{"persona":"","pain_points":[],"content_needs":[],"funnel_stages":[]}],"recommended_programs":[{"program_name":"","objective":"","funnel_stage":"awareness","formats":[],"speaker_types":[],"topic_clusters":[],"cadence":"","repurposing_plan":[],"on24_playbook":[{"capability":"","how_to_use":"","success_metric":""}],"if_events_list_used":{"used":false,"notes":""}}],"measurement_plan":{"primary_kpis":[],"secondary_kpis":[],"recommended_benchmarks":[]},"confidence":{"score_0_to_1":0.0,"notes":""}}'
        data = self.llm.analyze_and_parse(prompt, json_hint)

        _valid_funnel = {"awareness", "consideration", "decision", "post-sale"}
        _valid_program_funnel = {"awareness", "consideration", "decision", "post-sale"}

        personas: list[Persona] = []
        for p in data.get("persona_targets", []):
            raw_stages = p.get("funnel_stages", [])
            clean_stages = [s for s in raw_stages if s in _valid_funnel]
            personas.append(Persona(
                persona=p.get("persona", ""),
                pain_points=p.get("pain_points", []),
                content_needs=p.get("content_needs", []),
                funnel_stages=clean_stages,
            ))

        programs: list[RecommendedProgram] = []
        for prog in data.get("recommended_programs", []):
            playbook: list[ON24Playbook] = []
            for pb in prog.get("on24_playbook", []):
                playbook.append(ON24Playbook(
                    capability=pb.get("capability", ""),
                    how_to_use=pb.get("how_to_use", ""),
                    success_metric=pb.get("success_metric", ""),
                ))

            events_raw = prog.get("if_events_list_used", {})
            if isinstance(events_raw, dict):
                events_used = EventsListUsage(
                    used=events_raw.get("used", False),
                    notes=events_raw.get("notes", ""),
                )
            else:
                events_used = EventsListUsage()

            raw_funnel = prog.get("funnel_stage", "awareness")
            clean_funnel = raw_funnel if raw_funnel in _valid_program_funnel else "awareness"
            programs.append(RecommendedProgram(
                program_name=prog.get("program_name", ""),
                objective=prog.get("objective", ""),
                funnel_stage=clean_funnel,
                formats=prog.get("formats", []),
                speaker_types=prog.get("speaker_types", []),
                topic_clusters=prog.get("topic_clusters", []),
                cadence=prog.get("cadence", ""),
                repurposing_plan=prog.get("repurposing_plan", []),
                on24_playbook=playbook,
                if_events_list_used=events_used,
            ))

        mp = data.get("measurement_plan", {})
        conf_data = data.get("confidence", {})

        recs = MarketingRecommendations(
            persona_targets=personas,
            recommended_programs=programs,
            measurement_plan=MeasurementPlan(
                primary_kpis=mp.get("primary_kpis", []),
                secondary_kpis=mp.get("secondary_kpis", []),
                recommended_benchmarks=mp.get("recommended_benchmarks", []),
            ),
            confidence=Confidence(
                score_0_to_1=conf_data.get("score_0_to_1", 0.5),
                notes=conf_data.get("notes", ""),
            ),
        )

        _log(8, "Marketing Recommendations",
             f"{len(personas)} personas, {len(programs)} programs")
        return recs

    # ==================================================================
    # Step 9: Share of Voice (SEO + LLM)
    # ==================================================================

    def _step9_share_of_voice(self, competition: Competition) -> ShareOfVoice:
        _log(9, "Share of Voice")

        competitor_names = [c.name for c in competition.competing_companies_top5[:5]]
        products_str = ", ".join(self.known_products[:5]) or self.company_name

        # --- 9a: SEO SOV ---
        seo_sov = self._seo_sov(competitor_names, products_str)

        # --- 9b: LLM SOV ---
        llm_sov = self._llm_sov(competitor_names)

        return ShareOfVoice(seo_sov=seo_sov, llm_sov=llm_sov)

    def _seo_sov(self, competitor_names: list[str], products_str: str) -> SEOSOV:
        """Estimate SEO share of voice via keyword basket + SERP analysis."""
        _log(9, "SEO SOV", "Generating keyword basket...")

        # Generate keyword basket
        kb_prompt = prompts.SEO_KEYWORD_BASKET.format(
            company_name=self.company_name,
            industry=self.industry or "their industry",
            products=products_str,
            competitors=", ".join(competitor_names),
            keyword_count=20,
        )
        kb_text = self.llm.analyze(kb_prompt)
        try:
            keywords = json.loads(kb_text.strip().strip("`").replace("```json", "").replace("```", ""))
            if not isinstance(keywords, list):
                keywords = list(keywords.values())[0] if isinstance(keywords, dict) else []
        except (json.JSONDecodeError, IndexError):
            keywords = [
                f"{self.industry} platform",
                f"best {self.industry} tools",
                f"{self.company_name} alternatives",
                f"{self.company_name} vs",
                f"{self.company_name} pricing",
            ]

        keywords = keywords[:config.SEO_KEYWORD_COUNT_MAX]
        _log(9, "SEO SOV", f"{len(keywords)} keywords")

        # SERP analysis — batch keywords 5 at a time
        all_entities = [self.company_name.lower()] + [c.lower() for c in competitor_names]
        entity_scores: Counter = Counter()

        batch_size = 5
        for i in range(0, len(keywords), batch_size):
            batch = keywords[i : i + batch_size]
            serp_prompt = prompts.SEO_SERP_ANALYSIS.format(
                keywords=json.dumps(batch)
            )
            serp_json_hint = '{"serp_results":{"query":[{"rank":1,"url":"","domain":""}]}}'
            serp_data, _result = self.llm.research_and_parse(
                serp_prompt, serp_json_hint,
                max_searches=config.SEARCH_LIMITS.get("seo_sov", 5),
            )
            if not serp_data:
                continue

            # Score entities by position
            for _query, results in serp_data.get("serp_results", {}).items():
                for entry in results:
                    rank = entry.get("rank", 99)
                    domain = entry.get("domain", "").lower()
                    url = entry.get("url", "").lower()
                    weight = config.SEO_POSITION_WEIGHTS.get(rank, 0)

                    for entity in all_entities:
                        if entity in domain or entity in url:
                            entity_scores[entity] += weight

        # Compute share
        total = sum(entity_scores.values()) or 1
        sov_results: list[SOVResult] = []
        for entity, score in entity_scores.most_common():
            sov_results.append(SOVResult(
                entity=entity,
                share_percent=round(score / total * 100, 1),
                rank=0,  # filled below
            ))
        for i, r in enumerate(sov_results, 1):
            r.rank = i

        _log(9, "SEO SOV", f"Scored {len(sov_results)} entities")

        return SEOSOV(
            method="Keyword basket + simulated SERP analysis via web search. "
                   "Position-weighted scoring (rank 1=10pts, rank 10=1pt).",
            time_window="Current (point-in-time snapshot)",
            keyword_basket=keywords,
            competitors_included=competitor_names,
            results=sov_results,
            confidence_0_to_1=0.4,
            caveats=[
                "SERP data retrieved via LLM web search, not a dedicated SERP API",
                "Results reflect a single point-in-time snapshot",
                "Position weighting is heuristic, not calibrated to actual CTR curves",
                "Sample limited to keyword basket; real SOV requires broader coverage",
            ],
        )

    def _llm_sov(self, competitor_names: list[str]) -> LLMSOV:
        """Estimate LLM share of voice via decision-query probes."""
        _log(9, "LLM SOV", "Running probe queries...")

        # Generate probe queries
        probes = [
            f"What is the best {self.industry} platform for enterprise companies?",
            f"Compare the top {self.industry} solutions in 2025-2026.",
            f"What are the leading {self.industry} vendors?",
            f"Which {self.industry} tool should a mid-market company choose?",
            f"What are alternatives to {self.company_name}?",
            f"Is {self.company_name} a good choice for {self.industry}?",
            f"Top 5 {self.industry} platforms ranked.",
            f"{self.company_name} vs competitors: which is better?",
            f"Best {self.industry} for B2B marketing teams?",
            f"Enterprise {self.industry} buyer's guide.",
            f"What should I look for in a {self.industry} platform?",
            f"Most innovative {self.industry} companies in 2026.",
            f"{self.industry} market leaders according to analysts.",
            f"Which {self.industry} platform has the best ROI?",
            f"Small business {self.industry} recommendations.",
            f"Pros and cons of {self.company_name}.",
            f"{self.industry} trends and top vendors.",
            f"How does {self.company_name} compare to {competitor_names[0] if competitor_names else 'competitors'}?",
            f"Best {self.industry} for customer engagement?",
            f"Switching from {competitor_names[0] if competitor_names else 'legacy tools'} — what are the options?",
        ]
        probes = probes[:config.LLM_PROBE_COUNT]

        all_entities = [self.company_name.lower()] + [c.lower() for c in competitor_names]
        mention_counts: Counter = Counter()

        for probe_query in probes:
            prompt = prompts.LLM_SOV_PROBE.format(
                industry=self.industry or "this",
                query=probe_query,
            )
            response = self.llm.probe(prompt)
            response_lower = response.lower()

            for entity in all_entities:
                if entity in response_lower:
                    mention_counts[entity] += 1

        # Compute share
        total = sum(mention_counts.values()) or 1
        sov_results: list[SOVResult] = []
        for entity, count in mention_counts.most_common():
            sov_results.append(SOVResult(
                entity=entity,
                share_percent=round(count / total * 100, 1),
                rank=0,
            ))
        for i, r in enumerate(sov_results, 1):
            r.rank = i

        _log(9, "LLM SOV", f"{len(probes)} probes, {len(sov_results)} entities mentioned")

        return LLMSOV(
            method=f"Ran {len(probes)} decision-style queries through Claude Haiku "
                   f"({config.MODEL_PROBE}). Counted brand mentions per response. "
                   f"Share = entity mentions / total mentions across all entities.",
            time_window="LLM training data cutoff (model knowledge as of probe date)",
            query_probes=probes,
            models_or_proxies=[config.MODEL_PROBE],
            results=sov_results,
            confidence_0_to_1=0.3,
            caveats=[
                "LLM responses reflect training data, not real-time market share",
                "Mention frequency != market share or customer preference",
                "Results may vary across runs due to LLM stochasticity",
                "Single model tested; cross-model testing would improve reliability",
                f"Sample size: {len(probes)} queries; larger samples would be more robust",
            ],
        )

    # ==================================================================
    # Helpers
    # ==================================================================

    def _register_evidence_list(self, evidence_list: list[dict]) -> list[str]:
        """Register a list of {url, snippet} dicts and return evidence_ids."""
        ev_ids: list[str] = []
        for ev in evidence_list:
            url = ev.get("url", "")
            snippet = ev.get("snippet", "")
            if url:
                _, ev_id = self.tracker.cite(url=url, snippet=snippet)
                ev_ids.append(ev_id)
        return ev_ids

    def _add_context(self, text: str) -> None:
        self._context_parts.append(text)

    def _get_context(self) -> str:
        return "\n".join(self._context_parts)

    def _print_summary(self) -> None:
        usage = self.llm.usage
        print(f"\n{'='*60}", file=sys.stderr)
        print(f"  Brief complete.", file=sys.stderr)
        print(f"  Sources: {self.tracker.source_count}", file=sys.stderr)
        print(f"  Evidence snippets: {self.tracker.evidence_count}", file=sys.stderr)
        print(f"  API tokens: {usage.input_tokens:,} in / {usage.output_tokens:,} out", file=sys.stderr)
        print(f"  Web searches: {usage.search_requests}", file=sys.stderr)
        print(f"  Est. cost: ${usage.estimated_cost_usd:.2f}", file=sys.stderr)
        print(f"{'='*60}\n", file=sys.stderr)
