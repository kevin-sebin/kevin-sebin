"""Shared SVG theme primitives, neon green card shells, filters, and icons."""

from __future__ import annotations

import html
import math
from typing import Iterable


FONT_SANS = (
    "'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, "
    "Helvetica, Arial, sans-serif"
)
FONT_MONO = (
    "'JetBrains Mono', 'Fira Code', 'SFMono-Regular', Consolas, "
    "'Liberation Mono', Menlo, monospace"
)

# GitHub language colors with high-contrast neon fallback palette
LANGUAGE_COLORS: dict[str, str] = {
    "Python": "#3572A5",
    "TypeScript": "#3178C6",
    "JavaScript": "#F1E05A",
    "HTML": "#E34C26",
    "CSS": "#563D7C",
    "SQL": "#E38C00",
    "PLpgSQL": "#336790",
    "Shell": "#89E051",
    "Dockerfile": "#384D54",
    "Jupyter Notebook": "#DA5B0B",
    "Go": "#00ADD8",
    "Rust": "#DEA584",
    "Java": "#B07219",
    "C++": "#F34B7D",
    "C": "#555555",
    "Vue": "#41B883",
    "SCSS": "#C6538C",
    "Makefile": "#427819",
}

FALLBACK_DONUT_PALETTE = ["#3B82F6", "#22C55E", "#A855F7", "#FACC15", "#2DD4BF"]


def esc(text: str) -> str:
    """Escape XML/SVG special characters."""
    return html.escape(str(text), quote=True)


def fmt_compact(value: int) -> str:
    """Format numbers compactly like 64K when >= 1000, or comma-separated."""
    if value >= 1_000_000:
        formatted = f"{value / 1_000_000:.1f}M"
        return formatted.replace(".0M", "M")
    if value >= 10_000:
        return f"{round(value / 1000)}K"
    if value >= 1_000:
        formatted = f"{value / 1000:.1f}K"
        return formatted.replace(".0K", "K")
    return f"{value:,}"


def language_color(lang: str, idx: int = 0) -> str:
    """Return a color for a programming language."""
    if lang in LANGUAGE_COLORS:
        # Boost very dark GitHub colors for visibility on obsidian dark cards
        if lang == "Python":
            return "#3B82F6"
        if lang == "CSS":
            return "#A855F7"
        if lang == "Dockerfile":
            return "#38BDF8"
        if lang == "C":
            return "#94A3B8"
        return LANGUAGE_COLORS[lang]
    return FALLBACK_DONUT_PALETTE[idx % len(FALLBACK_DONUT_PALETTE)]


def svg_wrap(width: int, height: int, body: str, extra_style: str = "") -> str:
    """Wrap SVG content in a valid standalone UTF-8 SVG document."""
    style_block = f"<style>{extra_style}</style>" if extra_style else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'xmlns:xlink="http://www.w3.org/1999/xlink" '
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'fill="none">\n'
        f"{style_block}\n"
        f"{body}\n"
        f"</svg>\n"
    )


def card_shell_defs(
    uid: str,
    width: int,
    height: int,
    glow_spots: Iterable[tuple[str, str, str, str, float]] | None = None,
) -> str:
    """Build reusable SVG <defs> for the glowing green neon card shell.

    Each glow spot tuple is (cx, cy, r, hex_color, opacity).
    """
    if glow_spots is None:
        glow_spots = [
            ("24%", "8%", "48%", "#22c55e", 0.56),
            ("64%", "100%", "44%", "#84cc16", 0.24),
            ("98%", "75%", "34%", "#312e81", 0.38),
            ("2%", "88%", "28%", "#1e1b4b", 0.28),
        ]

    spot_defs = []
    for idx, (cx, cy, r, color, opacity) in enumerate(glow_spots):
        spot_defs.append(
            f'<radialGradient id="spot-{uid}-{idx}" cx="{cx}" cy="{cy}" r="{r}">'
            f'<stop offset="0%" stop-color="{color}" stop-opacity="{opacity}"/>'
            f'<stop offset="50%" stop-color="{color}" stop-opacity="{opacity * 0.42:.3f}"/>'
            f'<stop offset="100%" stop-color="{color}" stop-opacity="0"/>'
            f"</radialGradient>"
        )

    return f"""<defs>
  <clipPath id="outer-clip-{uid}">
    <rect x="0" y="0" width="{width}" height="{height}" rx="18"/>
  </clipPath>
  <linearGradient id="outer-stroke-{uid}" x1="0%" y1="0%" x2="100%" y2="100%">
    <stop offset="0%" stop-color="#22c55e" stop-opacity="0.68"/>
    <stop offset="35%" stop-color="#15803d" stop-opacity="0.42"/>
    <stop offset="75%" stop-color="#14532d" stop-opacity="0.34"/>
    <stop offset="100%" stop-color="#312e81" stop-opacity="0.52"/>
  </linearGradient>
  <linearGradient id="inner-stroke-{uid}" x1="0%" y1="0%" x2="100%" y2="100%">
    <stop offset="0%" stop-color="#4ade80" stop-opacity="0.52"/>
    <stop offset="50%" stop-color="#166534" stop-opacity="0.38"/>
    <stop offset="100%" stop-color="#1e3a28" stop-opacity="0.48"/>
  </linearGradient>
  <filter id="neon-glow-{uid}" x="-25%" y="-25%" width="150%" height="150%">
    <feGaussianBlur stdDeviation="3.5" result="blur"/>
    <feMerge>
      <feMergeNode in="blur"/>
      <feMergeNode in="SourceGraphic"/>
    </feMerge>
  </filter>
  <filter id="soft-glow-{uid}" x="-20%" y="-20%" width="140%" height="140%">
    <feGaussianBlur stdDeviation="1.8" result="blur"/>
    <feMerge>
      <feMergeNode in="blur"/>
      <feMergeNode in="SourceGraphic"/>
    </feMerge>
  </filter>
  {"".join(spot_defs)}
</defs>"""


def card_shell_layers(
    uid: str,
    width: int,
    height: int,
    spot_count: int = 4,
    inner_opacity: float = 0.52,
) -> str:
    """Render the outer obsidian card, ambient neon mesh glows, and inner frame."""
    spot_rects = "\n".join(
        f'  <rect x="0" y="0" width="{width}" height="{height}" fill="url(#spot-{uid}-{idx})"/>'
        for idx in range(spot_count)
    )
    return f"""<g clip-path="url(#outer-clip-{uid})">
  <rect x="0" y="0" width="{width}" height="{height}" fill="#070c08"/>
{spot_rects}
</g>
<rect x="0.75" y="0.75" width="{width - 1.5}" height="{height - 1.5}" rx="17.5"
      fill="none" stroke="url(#outer-stroke-{uid})" stroke-width="1.2"/>
<rect x="15" y="15" width="{width - 30}" height="{height - 30}" rx="14"
      fill="#050a06" fill-opacity="{inner_opacity}"
      stroke="url(#inner-stroke-{uid})" stroke-width="1"/>"""


def render_donut_chart(
    cx: float,
    cy: float,
    radius: float,
    stroke_width: float,
    languages: list[tuple[str, float]],
) -> str:
    """Render a multi-segment SVG donut chart with top percentage centered."""
    if not languages:
        languages = [("Python", 100.0)]

    total = sum(max(pct, 0.0) for _, pct in languages)
    if total <= 0:
        languages = [("Python", 100.0)]
        total = 100.0

    normalized = [(name, (pct / total) * 100.0) for name, pct in languages[:4]]
    top_pct = round(normalized[0][1])

    circ = 2.0 * math.pi * radius
    segments = [
        f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" '
        f'stroke="#102416" stroke-width="{stroke_width}"/>'
    ]
    offset = 0.0
    for idx, (lang, pct) in enumerate(normalized):
        seg_len = (pct / 100.0) * circ
        if seg_len <= 0.2:
            continue
        color = language_color(lang, idx)
        segments.append(
            f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="none" '
            f'stroke="{color}" stroke-width="{stroke_width}" '
            f'stroke-dasharray="{seg_len:.2f} {circ - seg_len:.2f}" '
            f'stroke-dashoffset="{-offset:.2f}" '
            f'transform="rotate(-90 {cx} {cy})"/>'
        )
        offset += seg_len

    segments.append(
        f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" '
        f'font-family="{FONT_MONO}" font-size="10.5" font-weight="700" '
        f'fill="#d1d5db">{top_pct}%</text>'
    )
    return "\n".join(segments)


def wrap_lines(text: str, max_chars: int = 44, max_lines: int = 2) -> list[str]:
    """Wrap description text cleanly to a fixed number of lines."""
    words = text.strip().split()
    if not words:
        return [""]
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip() if current else word
        if len(candidate) <= max_chars:
            current = candidate
        else:
            if current:
                lines.append(current)
                current = word
            else:
                lines.append(word[: max_chars - 1] + "…")
                current = ""
            if len(lines) == max_lines:
                break
    if current and len(lines) < max_lines:
        lines.append(current)
    elif current and len(lines) == max_lines:
        # Ellipsize last line if overflowed
        last = lines[-1]
        if len(last) > max_chars - 1:
            last = last[: max_chars - 1]
        lines[-1] = last.rstrip(".") + "…"
    return lines[:max_lines]
