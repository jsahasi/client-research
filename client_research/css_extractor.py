"""Three-tier brand design extraction: CSS variables → computed styles → LLM fallback."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from urllib.parse import urljoin

import cssutils
import requests
from bs4 import BeautifulSoup

# Suppress cssutils noisy logging
cssutils.log.setLevel(50)

# ---------------------------------------------------------------------------
# Data containers
# ---------------------------------------------------------------------------

@dataclass
class ExtractedColor:
    name: str
    hex: str
    source_method: str      # "css_variable" | "computed_style" | "inferred"
    evidence_snippet: str = ""
    confidence: float = 0.0


@dataclass
class ExtractedFont:
    name: str
    type: str               # "websafe" | "google" | "adobe" | "custom"
    css_stack: str = ""
    source_method: str = ""
    evidence_snippet: str = ""
    confidence: float = 0.0


@dataclass
class BrandDesignTokens:
    colors: list[ExtractedColor] = field(default_factory=list)
    fonts: list[ExtractedFont] = field(default_factory=list)
    page_url: str = ""


# Well-known brand-related CSS variable patterns
_COLOR_VAR_PATTERNS = re.compile(
    r"--(primary|secondary|accent|brand|main|base|bg|background|text|heading|cta|button|link|nav)"
    r"[-_]?(color|bg|background|foreground)?",
    re.IGNORECASE,
)

_HEX_RE = re.compile(r"#(?:[0-9a-fA-F]{3,4}){1,2}\b")
_RGB_RE = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)")

_GOOGLE_FONTS_RE = re.compile(r"fonts\.googleapis\.com/css2?\?family=([^&\"']+)")
_ADOBE_FONTS_RE = re.compile(r"use\.typekit\.net/([^\"']+)")

WEBSAFE_FONTS = {
    "arial", "helvetica", "times new roman", "times", "courier new", "courier",
    "georgia", "verdana", "trebuchet ms", "palatino", "garamond", "tahoma",
    "impact", "comic sans ms", "lucida console", "lucida sans",
}

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; ON24-ResearchBot/1.0)"
}


# ---------------------------------------------------------------------------
# Main extractor
# ---------------------------------------------------------------------------

class CSSExtractor:
    """Extract brand colors and fonts from a website."""

    def __init__(self, domain: str, timeout: int = 15) -> None:
        self.domain = domain.strip().rstrip("/")
        if not self.domain.startswith("http"):
            self.domain = f"https://{self.domain}"
        self.timeout = timeout
        self._session = requests.Session()
        self._session.headers.update(HEADERS)

    def extract(self) -> BrandDesignTokens:
        """Run the full 3-tier extraction pipeline."""
        tokens = BrandDesignTokens(page_url=self.domain)

        try:
            html = self._fetch_page(self.domain)
        except Exception:
            return tokens  # graceful degradation

        soup = BeautifulSoup(html, "html.parser")

        # --- Tier 1: CSS Variables ---
        css_texts = self._collect_css(soup)
        tier1_colors = self._extract_css_variables(css_texts)
        if tier1_colors:
            tokens.colors.extend(tier1_colors)

        # --- Tier 1 + 2: Font extraction ---
        tier_fonts = self._extract_fonts(soup, css_texts)
        tokens.fonts.extend(tier_fonts)

        # --- Tier 2: Computed styles from key elements ---
        if len(tokens.colors) < 3:
            tier2_colors = self._extract_computed_colors(soup, css_texts)
            tokens.colors.extend(tier2_colors)

        # Deduplicate colors by hex value
        seen_hex: set[str] = set()
        unique_colors: list[ExtractedColor] = []
        for c in tokens.colors:
            if c.hex.lower() not in seen_hex:
                seen_hex.add(c.hex.lower())
                unique_colors.append(c)
        tokens.colors = unique_colors

        return tokens

    # ------------------------------------------------------------------
    # HTTP
    # ------------------------------------------------------------------

    def _fetch_page(self, url: str) -> str:
        resp = self._session.get(url, timeout=self.timeout)
        resp.raise_for_status()
        return resp.text

    # ------------------------------------------------------------------
    # CSS collection
    # ------------------------------------------------------------------

    def _collect_css(self, soup: BeautifulSoup) -> list[str]:
        """Gather all inline <style> blocks and linked stylesheets."""
        css_texts: list[str] = []

        # Inline styles
        for style_tag in soup.find_all("style"):
            if style_tag.string:
                css_texts.append(style_tag.string)

        # Linked stylesheets (limit to first 5 to avoid timeouts)
        for link in soup.find_all("link", rel="stylesheet")[:5]:
            href = link.get("href", "")
            if not href:
                continue
            full_url = urljoin(self.domain, href)
            try:
                css_text = self._fetch_page(full_url)
                css_texts.append(css_text)
            except Exception:
                continue

        return css_texts

    # ------------------------------------------------------------------
    # Tier 1: CSS Variables
    # ------------------------------------------------------------------

    def _extract_css_variables(self, css_texts: list[str]) -> list[ExtractedColor]:
        """Find brand-related CSS custom properties."""
        colors: list[ExtractedColor] = []

        for css in css_texts:
            # Find :root or html blocks with variables
            root_blocks = re.findall(
                r"(?::root|html)\s*\{([^}]+)\}", css, re.IGNORECASE
            )
            for block in root_blocks:
                for line in block.split(";"):
                    line = line.strip()
                    if not line.startswith("--"):
                        continue
                    parts = line.split(":", 1)
                    if len(parts) != 2:
                        continue
                    var_name, var_value = parts[0].strip(), parts[1].strip()

                    if not _COLOR_VAR_PATTERNS.search(var_name):
                        continue

                    hex_val = self._to_hex(var_value)
                    if hex_val:
                        label = self._classify_color_role(var_name)
                        colors.append(
                            ExtractedColor(
                                name=label,
                                hex=hex_val,
                                source_method="css_variable",
                                evidence_snippet=f"{var_name}: {var_value}",
                                confidence=0.9,
                            )
                        )

        return colors

    # ------------------------------------------------------------------
    # Tier 2: Computed / inline styles from key elements
    # ------------------------------------------------------------------

    def _extract_computed_colors(
        self, soup: BeautifulSoup, css_texts: list[str]
    ) -> list[ExtractedColor]:
        """Extract colors from prominent elements (hero, CTA, nav)."""
        colors: list[ExtractedColor] = []

        # Check inline styles on key elements
        selectors = [
            ("nav", "Navigation"),
            ("header", "Header"),
            (".hero", "Hero section"),
            (".cta", "CTA element"),
            ("a.btn", "Button link"),
            ("button", "Button"),
        ]

        for selector, label in selectors:
            elements = soup.select(selector)[:3]
            for el in elements:
                style = el.get("style", "")
                if not style:
                    continue
                hex_vals = _HEX_RE.findall(style)
                for h in hex_vals:
                    colors.append(
                        ExtractedColor(
                            name=label,
                            hex=h,
                            source_method="computed_style",
                            evidence_snippet=f'style="{style[:60]}"',
                            confidence=0.6,
                        )
                    )

        # Also scan full CSS for common selectors
        key_selectors = [
            r"\.btn-primary\s*\{([^}]+)\}",
            r"\.cta\s*\{([^}]+)\}",
            r"nav\s*\{([^}]+)\}",
            r"a\s*\{([^}]+)\}",
            r"\.hero\s*\{([^}]+)\}",
        ]
        for css in css_texts:
            for pattern in key_selectors:
                for block in re.findall(pattern, css, re.IGNORECASE):
                    for prop in ("background-color", "background", "color"):
                        match = re.search(
                            rf"{prop}\s*:\s*([^;]+)", block, re.IGNORECASE
                        )
                        if match:
                            hex_val = self._to_hex(match.group(1).strip())
                            if hex_val:
                                colors.append(
                                    ExtractedColor(
                                        name=prop,
                                        hex=hex_val,
                                        source_method="computed_style",
                                        evidence_snippet=f"{prop}: {match.group(1).strip()[:40]}",
                                        confidence=0.5,
                                    )
                                )

        return colors

    # ------------------------------------------------------------------
    # Fonts
    # ------------------------------------------------------------------

    def _extract_fonts(
        self, soup: BeautifulSoup, css_texts: list[str]
    ) -> list[ExtractedFont]:
        """Extract fonts from CSS and webfont links."""
        fonts: list[ExtractedFont] = []
        seen: set[str] = set()

        # Google Fonts from <link> tags
        for link in soup.find_all("link"):
            href = link.get("href", "")
            gf_match = _GOOGLE_FONTS_RE.search(href)
            if gf_match:
                families = gf_match.group(1).replace("+", " ").split("|")
                for fam in families:
                    name = fam.split(":")[0].strip()
                    if name.lower() not in seen:
                        seen.add(name.lower())
                        fonts.append(
                            ExtractedFont(
                                name=name,
                                type="google",
                                css_stack=f'"{name}", sans-serif',
                                source_method="google_fonts_link",
                                evidence_snippet=f"Google Fonts: {name}",
                                confidence=0.9,
                            )
                        )

        # Adobe Fonts (Typekit)
        for script in soup.find_all("script"):
            src = script.get("src", "")
            af_match = _ADOBE_FONTS_RE.search(src)
            if af_match:
                fonts.append(
                    ExtractedFont(
                        name=f"Adobe Fonts kit: {af_match.group(1)}",
                        type="adobe",
                        source_method="typekit_script",
                        evidence_snippet=f"Typekit: {af_match.group(1)}",
                        confidence=0.7,
                    )
                )

        # CSS font-family on body / headings
        font_patterns = [
            (r"body\s*\{[^}]*font-family\s*:\s*([^;]+)", "body"),
            (r"h[1-6]\s*\{[^}]*font-family\s*:\s*([^;]+)", "heading"),
            (r"\.heading\s*\{[^}]*font-family\s*:\s*([^;]+)", "heading"),
            (r"p\s*\{[^}]*font-family\s*:\s*([^;]+)", "body"),
        ]
        for css in css_texts:
            for pattern, role in font_patterns:
                matches = re.findall(pattern, css, re.IGNORECASE)
                for stack in matches:
                    stack = stack.strip().strip("'\"")
                    primary_font = stack.split(",")[0].strip().strip("'\"")
                    if primary_font.lower() not in seen:
                        seen.add(primary_font.lower())
                        font_type = "websafe" if primary_font.lower() in WEBSAFE_FONTS else "custom"
                        fonts.append(
                            ExtractedFont(
                                name=primary_font,
                                type=font_type,
                                css_stack=stack,
                                source_method=f"css_font_family_{role}",
                                evidence_snippet=f"font-family: {stack[:50]}",
                                confidence=0.8,
                            )
                        )

        return fonts

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _to_hex(value: str) -> str | None:
        """Convert a CSS color value to hex, or return None."""
        value = value.strip().lower()

        # Already hex
        hex_match = _HEX_RE.search(value)
        if hex_match:
            h = hex_match.group()
            # Expand 3-char hex
            if len(h) == 4:
                h = f"#{h[1]*2}{h[2]*2}{h[3]*2}"
            return h.upper()

        # rgb(a)
        rgb_match = _RGB_RE.search(value)
        if rgb_match:
            r, g, b = int(rgb_match.group(1)), int(rgb_match.group(2)), int(rgb_match.group(3))
            return f"#{r:02X}{g:02X}{b:02X}"

        return None

    @staticmethod
    def _classify_color_role(var_name: str) -> str:
        """Map CSS variable name to a role label."""
        lower = var_name.lower()
        if "primary" in lower or "brand" in lower or "main" in lower:
            return "primary"
        if "secondary" in lower:
            return "secondary"
        if "accent" in lower or "cta" in lower or "button" in lower:
            return "accent"
        if "bg" in lower or "background" in lower:
            return "background"
        if "text" in lower or "foreground" in lower:
            return "text"
        return "other"
