"""Generators for each of the five neon-green GitHub profile SVG cards."""

from __future__ import annotations

import math
from typing import Iterable

from .github_client import ProfileData
from .svg_theme import (
    FONT_MONO,
    FONT_SANS,
    card_shell_defs,
    card_shell_layers,
    esc,
    fmt_compact,
    render_donut_chart,
    svg_wrap,
    wrap_lines,
)


CARD_WIDTH = 900


def render_header_card(data: ProfileData) -> str:
    """Card 1: Avatar, identity, tagline, quote, total stars, and 5 tech stack pills."""
    uid = "hdr"
    height = 232
    defs = card_shell_defs(
        uid,
        CARD_WIDTH,
        height,
        glow_spots=[
            ("24%", "8%", "48%", "#22c55e", 0.58),
            ("58%", "100%", "44%", "#84cc16", 0.24),
            ("98%", "74%", "34%", "#312e81", 0.38),
            ("2%", "90%", "26%", "#1e1b4b", 0.26),
        ],
    )
    shell = card_shell_layers(uid, CARD_WIDTH, height, spot_count=4)

    # Avatar section
    av_cx, av_cy, av_r = 98, 114, 44
    if data.avatar_data_uri:
        avatar_inner = (
            f'<image href="{esc(data.avatar_data_uri)}" '
            f'x="{av_cx - av_r}" y="{av_cy - av_r}" '
            f'width="{av_r * 2}" height="{av_r * 2}" '
            f'preserveAspectRatio="xMidYMid slice" clip-path="url(#avatar-clip)"/>'
        )
    else:
        avatar_inner = (
            f'<circle cx="{av_cx}" cy="{av_cy}" r="{av_r}" fill="#0a1f10"/>'
            f'<text x="{av_cx}" y="{av_cy + 11}" text-anchor="middle" '
            f'font-family="{FONT_SANS}" font-size="30" font-weight="800" '
            f'fill="#22ee68">KS</text>'
        )

    avatar_block = f"""<defs>
  <clipPath id="avatar-clip">
    <circle cx="{av_cx}" cy="{av_cy}" r="{av_r}"/>
  </clipPath>
</defs>
<circle cx="{av_cx}" cy="{av_cy}" r="{av_r + 9}" fill="none" stroke="#22c55e" stroke-opacity="0.26" stroke-width="1"/>
<circle cx="{av_cx}" cy="{av_cy}" r="{av_r + 2.5}" fill="none" stroke="#22c55e" stroke-opacity="0.9" stroke-width="2.2" filter="url(#soft-glow-{uid})"/>
{avatar_inner}"""

    # Identity & copy
    identity_block = f"""<path d="M 164 46 Q 275 26 378 54" fill="none" stroke="#4ade80" stroke-opacity="0.28" stroke-width="1.2"/>
<text x="166" y="54" font-family="{FONT_MONO}" font-size="13.5" font-weight="600" fill="#4ade80">@{esc(data.username)}</text>
<text x="166" y="92" font-family="{FONT_SANS}" font-size="36" font-weight="800" fill="#22ee68">{esc(data.display_name)}</text>
<text x="166" y="117" font-family="{FONT_SANS}" font-size="13" font-weight="500" fill="#b6f7cb" fill-opacity="0.92">{esc(data.tagline)}</text>
<text x="166" y="138" font-family="{FONT_SANS}" font-size="12.5" fill="#9fb8a7">{esc(data.quote)}</text>"""

    # Top-right Total Stars
    stars_str = fmt_compact(data.total_stars)
    stars_block = f"""<text x="848" y="86" text-anchor="end" font-family="{FONT_SANS}" font-size="32" font-weight="800" fill="#22ee68">{esc(stars_str)}</text>
<text x="848" y="104" text-anchor="end" font-family="{FONT_MONO}" font-size="9.5" letter-spacing="1.8" fill="#94ad9b">TOTAL STARS</text>"""

    # Tech stack pills (5 focused backend/infra skills)
    stack = ["Python", "FastAPI", "PostgreSQL", "Redis", "Docker"]
    pills_svg = []
    px = 166
    py = 158
    for label in stack:
        pw = max(76, round(len(label) * 7.8 + 30))
        pills_svg.append(
            f'<g transform="translate({px}, {py})">\n'
            f'  <rect x="0" y="0" width="{pw}" height="28" rx="14" '
            f'fill="#08140c" fill-opacity="0.88" stroke="#1e4d2b" stroke-width="1"/>\n'
            f'  <text x="{pw / 2:.1f}" y="18" text-anchor="middle" '
            f'font-family="{FONT_MONO}" font-size="11.5" font-weight="500" fill="#86efac">{esc(label)}</text>\n'
            f"</g>"
        )
        px += pw + 10

    body = "\n".join([defs, shell, avatar_block, identity_block, stars_block, *pills_svg])
    return svg_wrap(CARD_WIDTH, height, body)


def render_projects_card(data: ProfileData) -> str:
    """Card 2: PROJECTS.LIST terminal heading + 2x2 project cards with donut charts."""
    uid = "prj"
    height = 440
    defs = card_shell_defs(
        uid,
        CARD_WIDTH,
        height,
        glow_spots=[
            ("26%", "6%", "46%", "#22c55e", 0.56),
            ("28%", "98%", "42%", "#16a34a", 0.34),
            ("82%", "12%", "34%", "#15803d", 0.24),
            ("98%", "82%", "34%", "#312e81", 0.38),
        ],
    )
    shell = card_shell_layers(uid, CARD_WIDTH, height, spot_count=4)

    header_bar = f"""<text x="36" y="40" font-family="{FONT_MONO}" font-size="11.5" font-weight="600" letter-spacing="2.2" fill="#4ade80">PROJECTS.LIST</text>
<text x="206" y="40" font-family="{FONT_MONO}" font-size="11" fill="#688871">./projects.sh --all</text>
<text x="864" y="40" text-anchor="end" font-family="{FONT_MONO}" font-size="11" fill="#688871">{len(data.repos)} projects</text>
<line x1="15" y1="55" x2="885" y2="55" stroke="#173520" stroke-width="1"/>"""

    card_positions = [(35, 73), (458, 73), (35, 249), (458, 249)]
    card_w, card_h = 407, 158
    cards_svg: list[str] = []

    for idx, repo in enumerate(data.repos[:4]):
        cx, cy = card_positions[idx]
        desc_lines = wrap_lines(repo.description, max_chars=46, max_lines=2)
        desc_svg = "\n".join(
            f'  <text x="18" y="{76 + li * 15}" font-family="{FONT_SANS}" '
            f'font-size="11.5" fill="#95b39e">{esc(line)}</text>'
            for li, line in enumerate(desc_lines)
        )

        # Topic pills
        tx = 18
        ty = 105
        topic_svg: list[str] = []
        for topic in repo.topics[:3]:
            tw = max(44, round(len(topic) * 6.5 + 18))
            if tx + tw > 304:
                break
            topic_svg.append(
                f'  <rect x="{tx}" y="{ty}" width="{tw}" height="19" rx="9.5" '
                f'fill="#0b2413" stroke="#1d4d2a" stroke-width="1"/>\n'
                f'  <text x="{tx + tw / 2:.1f}" y="{ty + 13}" text-anchor="middle" '
                f'font-family="{FONT_MONO}" font-size="9.5" fill="#4ade80">{esc(topic)}</text>'
            )
            tx += tw + 7

        donut = render_donut_chart(
            cx=352, cy=93, radius=26, stroke_width=6, languages=repo.languages
        )

        # Star icon + count + updated relative time
        star_path = (
            "M 23.5 135.2 L 24.9 138.1 L 28.1 138.5 L 25.8 140.8 "
            "L 26.3 144.0 L 23.5 142.5 L 20.7 144.0 L 21.2 140.8 "
            "L 18.9 138.5 L 22.1 138.1 Z"
        )
        cards_svg.append(
            f'<a href="{esc(repo.url)}" target="_blank">\n'
            f'<g transform="translate({cx}, {cy})">\n'
            f'  <rect x="0" y="0" width="{card_w}" height="{card_h}" rx="11" '
            f'fill="#060d08" fill-opacity="0.76" stroke="#193a22" stroke-width="1"/>\n'
            f'  <line x1="0" y1="28" x2="{card_w}" y2="28" stroke="#122a19" stroke-width="1"/>\n'
            f'  <circle cx="15" cy="14" r="2.3" fill="#22c55e"/>\n'
            f'  <text x="24" y="17.5" font-family="{FONT_MONO}" font-size="10.5" fill="#688671">{esc(repo.name)}</text>\n'
            f'  <circle cx="391" cy="14" r="2.8" fill="#4ade80" fill-opacity="0.85"/>\n'
            f'  <text x="18" y="55" font-family="{FONT_SANS}" font-size="17" font-weight="700" fill="#4ade80">'
            f'{esc(repo.name)} <tspan class="cursor-blink" fill="#22ee68">_</tspan></text>\n'
            f'{desc_svg}\n'
            f'{"".join(topic_svg)}\n'
            f'  <path d="{star_path}" fill="#818cf8"/>\n'
            f'  <text x="33" y="143" font-family="{FONT_MONO}" font-size="10" fill="#6b8573">'
            f'{esc(fmt_compact(repo.stars))}  {esc(repo.updated)}</text>\n'
            f'  {donut}\n'
            f"</g>\n"
            f"</a>"
        )

    extra_css = (
        "@keyframes blinkCursor { 0%, 49% { opacity: 1; } 50%, 100% { opacity: 0.25; } }\n"
        ".cursor-blink { animation: blinkCursor 1.4s infinite; }"
    )
    body = "\n".join([defs, shell, header_bar, *cards_svg])
    return svg_wrap(CARD_WIDTH, height, body, extra_style=extra_css)


def _build_snake_cycle(cols: int = 53, rows: int = 7) -> list[tuple[int, int]]:
    """Build a 370-cell continuous 4-connected closed loop across the 53x7 grid."""
    path: list[tuple[int, int]] = []
    # Down col 0: (0,0) -> (0,6)
    for r in range(rows):
        path.append((0, r))

    # 25 column pairs (1,2) .. (49,50) spanning rows 1..6
    for c in range(1, cols - 2, 2):
        # Up col c: row 6 -> 1
        for r in range(rows - 1, 0, -1):
            path.append((c, r))
        # Down col c+1: row 1 -> 6
        for r in range(1, rows):
            path.append((c + 1, r))

    # Final 2 columns (51, 52) climbing from (51,6) to (52,0)
    # Leaves out only (52,6) so total length is 370 (even)
    c1, c2 = cols - 2, cols - 1
    path.append((c1, 6))
    for r in (5, 4, 3, 2, 1):
        if r % 2 == 1:
            path.append((c1, r))
            path.append((c2, r))
        else:
            path.append((c2, r))
            path.append((c1, r))
    # Currently at (c2, 1) because r=1 ends on c2! Step up to (c2, 0)
    path.append((c2, 0))

    # Return along row 0 from c2-1 down to col 1 -> wraps smoothly to (0,0)
    for c in range(c2 - 1, 0, -1):
        path.append((c, 0))

    return path


def _compress_corners(
    cycle: list[tuple[int, int]], start_target: tuple[int, int] = (20, 1)
) -> list[tuple[int, int]]:
    """Rotate cycle so t=0 begins near start_target, then keep corner waypoints."""
    if start_target in cycle:
        idx = cycle.index(start_target)
        cycle = cycle[idx:] + cycle[:idx]

    n = len(cycle)
    corners: list[tuple[int, int]] = [cycle[0]]
    for i in range(1, n):
        prev_pt = cycle[i - 1]
        cur_pt = cycle[i]
        next_pt = cycle[(i + 1) % n]
        dx1, dy1 = cur_pt[0] - prev_pt[0], cur_pt[1] - prev_pt[1]
        dx2, dy2 = next_pt[0] - cur_pt[0], next_pt[1] - cur_pt[1]
        if (dx1, dy1) != (dx2, dy2):
            corners.append(cur_pt)
    corners.append(cycle[0])  # close loop cleanly
    return corners


def _build_snake_keyframes(
    corners: list[tuple[int, int]],
    start_x: float,
    start_y: float,
    step_x: float,
    step_y: float,
) -> str:
    """Create constant-speed CSS @keyframes moving across corner waypoints."""
    seg_lengths: list[float] = []
    for i in range(len(corners) - 1):
        c1, r1 = corners[i]
        c2, r2 = corners[i + 1]
        dist = math.hypot((c2 - c1) * step_x, (r2 - r1) * step_y)
        seg_lengths.append(dist)

    total_len = sum(seg_lengths) or 1.0
    cum = 0.0
    lines: list[str] = []
    for i, (col, row) in enumerate(corners):
        pct = (cum / total_len) * 100.0
        tx = start_x + col * step_x
        ty = start_y + row * step_y
        lines.append(f"  {pct:.3f}% {{ transform: translate({tx:.2f}px, {ty:.2f}px); }}")
        if i < len(seg_lengths):
            cum += seg_lengths[i]
    return "@keyframes snakeMove {\n" + "\n".join(lines) + "\n}"


def render_snake_card(data: ProfileData) -> str:
    """Card 3: SNAKE TRAIL contribution calendar with pure-CSS animated snake."""
    uid = "snk"
    height = 256
    defs = card_shell_defs(
        uid,
        CARD_WIDTH,
        height,
        glow_spots=[
            ("26%", "8%", "46%", "#22c55e", 0.56),
            ("56%", "100%", "44%", "#84cc16", 0.28),
            ("98%", "76%", "32%", "#312e81", 0.38),
            ("2%", "85%", "26%", "#1e1b4b", 0.26),
        ],
    )
    shell = card_shell_layers(uid, CARD_WIDTH, height, spot_count=4)

    header = f"""<text x="38" y="45" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" letter-spacing="2.0" fill="#4ade80">SNAKE TRAIL</text>
<text x="38" y="70" font-family="{FONT_SANS}" font-size="19" font-weight="700" fill="#4ade80">{data.total_contributions:,} contributions, one continuous run</text>
<circle cx="819" cy="43" r="2.8" fill="#22ee68" class="live-dot"/>
<text x="862" y="47" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" font-weight="600" letter-spacing="1.6" fill="#4ade80">LIVE</text>"""

    start_x = 48.0
    start_y = 95.0
    step_x = 15.2
    step_y = 16.0
    cell_size = 11.5

    level_styles = {
        0: ("#0b1a0f", "#132919"),
        1: ("#14532d", "#166534"),
        2: ("#15803d", "#16a34a"),
        3: ("#22c55e", "#4ade80"),
        4: ("#4ade80", "#86efac"),
    }

    grid_rects: list[str] = []
    for col in range(53):
        week = data.calendar_weeks[col] if col < len(data.calendar_weeks) else [0] * 7
        for row in range(7):
            lvl = week[row] if row < len(week) else 0
            fill, stroke = level_styles.get(lvl, level_styles[0])
            rx = start_x + col * step_x
            ry = start_y + row * step_y
            grid_rects.append(
                f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cell_size}" height="{cell_size}" '
                f'rx="2.5" fill="{fill}" stroke="{stroke}" stroke-width="0.6"/>'
            )

    cycle = _build_snake_cycle(53, 7)
    corners = _compress_corners(cycle, start_target=(20, 1))
    keyframes = _build_snake_keyframes(corners, start_x, start_y, step_x, step_y)

    # Duration of one full 370-cell lap (in seconds)
    duration = 48.0
    # Snake head + 6 glowing body segments + 4 fading trail dots (matching screenshot!)
    snake_elements: list[str] = []

    # Trail dots furthest behind head
    trail_dots = [
        (0.68, 2.2, 0.28),
        (0.58, 2.5, 0.42),
        (0.48, 2.8, 0.60),
        (0.38, 3.2, 0.78),
    ]
    for idx, (delay, rad, op) in enumerate(trail_dots):
        snake_elements.append(
            f'<g class="snake-seg" style="animation-delay: -{delay:.2f}s">\n'
            f'  <circle cx="{cell_size / 2:.2f}" cy="{cell_size / 2:.2f}" r="{rad}" '
            f'fill="#4ade80" fill-opacity="{op}"/>\n'
            f"</g>"
        )

    # Body segments
    body_specs = [
        (0.30, 8.5, "#15803d", 0.68),
        (0.24, 9.2, "#16a34a", 0.78),
        (0.18, 9.8, "#22c55e", 0.88),
        (0.12, 10.4, "#4ade80", 0.94),
        (0.06, 11.0, "#86efac", 0.98),
    ]
    for delay, size, fill, op in body_specs:
        offset = (cell_size - size) / 2.0
        snake_elements.append(
            f'<g class="snake-seg" style="animation-delay: -{delay:.2f}s">\n'
            f'  <rect x="{offset:.2f}" y="{offset:.2f}" width="{size:.1f}" height="{size:.1f}" '
            f'rx="3" fill="{fill}" fill-opacity="{op}"/>\n'
            f"</g>"
        )

    # Bright glowing white-green head with tiny dark eyes (matching screenshot)
    snake_elements.append(
        f'<g class="snake-seg" style="animation-delay: 0s" filter="url(#neon-glow-{uid})">\n'
        f'  <rect x="-1" y="-1" width="{cell_size + 2:.1f}" height="{cell_size + 2:.1f}" '
        f'rx="4" fill="#d9ffe6" stroke="#4ade80" stroke-width="1"/>\n'
        f'  <circle cx="3.6" cy="4.4" r="1.2" fill="#052e16"/>\n'
        f'  <circle cx="8.0" cy="4.4" r="1.2" fill="#052e16"/>\n'
        f"</g>"
    )

    extra_css = (
        f"{keyframes}\n"
        f"@keyframes livePulse {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}\n"
        f".live-dot {{ animation: livePulse 1.8s ease-in-out infinite; }}\n"
        f".snake-seg {{ animation: snakeMove {duration:.1f}s linear infinite; will-change: transform; }}"
    )

    body = "\n".join([defs, shell, header, *grid_rects, *snake_elements])
    return svg_wrap(CARD_WIDTH, height, body, extra_style=extra_css)


def render_stats_card(data: ProfileData) -> str:
    """Card 4: Profile Signal (Stars, Contributions, Public Repositories, Pull Requests)."""
    uid = "sts"
    height = 230
    defs = card_shell_defs(
        uid,
        CARD_WIDTH,
        height,
        glow_spots=[
            ("30%", "8%", "46%", "#22c55e", 0.56),
            ("58%", "100%", "44%", "#84cc16", 0.24),
            ("98%", "74%", "32%", "#312e81", 0.38),
            ("2%", "88%", "24%", "#1e1b4b", 0.26),
        ],
    )
    shell = card_shell_layers(uid, CARD_WIDTH, height, spot_count=4)

    header = f"""<text x="38" y="56" font-family="{FONT_SANS}" font-size="25" font-weight="800" fill="#22ee68">Profile Signal</text>
<text x="38" y="77" font-family="{FONT_SANS}" font-size="12" fill="#68c987">Live GitHub stats · @{esc(data.username)}</text>"""

    # Compute visual fill ratios for the 4 neon progress bars
    metrics = [
        ("Stars", fmt_compact(data.total_stars), data.total_stars, max(20, data.total_stars), "#22ee68"),
        (
            "Contributions",
            f"{data.total_contributions:,}",
            data.total_contributions,
            max(500, data.total_contributions * 2),
            "#818cf8",
        ),
        (
            "Public Repositories",
            f"{data.public_repos:,}",
            data.public_repos,
            max(50, data.public_repos * 3),
            "#facc15",
        ),
        (
            "Pull Requests",
            f"{data.pull_requests:,}",
            data.pull_requests,
            max(40, data.pull_requests * 2),
            "#2dd4bf",
        ),
    ]

    cards_svg: list[str] = []
    start_x = 38
    card_w = 194
    gap = 14
    card_y = 96
    card_h = 98
    track_w = 158

    for idx, (label, display_val, raw_val, scale_max, color) in enumerate(metrics):
        sx = start_x + idx * (card_w + gap)
        ratio = max(0.14, min(1.0, raw_val / max(1, scale_max)))
        fill_w = round(track_w * ratio, 1)

        cards_svg.append(
            f'<g transform="translate({sx}, {card_y})">\n'
            f'  <rect x="0" y="0" width="{card_w}" height="{card_h}" rx="11" '
            f'fill="#060d08" fill-opacity="0.78" stroke="#193a22" stroke-width="1"/>\n'
            f'  <text x="18" y="27" font-family="{FONT_SANS}" font-size="12" font-weight="500" fill="#95aa9b">{esc(label)}</text>\n'
            f'  <text x="18" y="64" font-family="{FONT_SANS}" font-size="28" font-weight="800" fill="{color}">{esc(display_val)}</text>\n'
            f'  <rect x="18" y="79" width="{track_w}" height="5" rx="2.5" fill="#132619"/>\n'
            f'  <rect x="18" y="79" width="{fill_w}" height="5" rx="2.5" fill="{color}"/>\n'
            f"</g>"
        )

    body = "\n".join([defs, shell, header, *cards_svg])
    return svg_wrap(CARD_WIDTH, height, body)


def render_footer_card(data: ProfileData) -> str:
    """Card 5: Footer card with glowing pill badges (GitHub, LinkedIn, LeetCode, Email)."""
    uid = "ftr"
    height = 110
    defs = card_shell_defs(
        uid,
        CARD_WIDTH,
        height,
        glow_spots=[
            ("28%", "8%", "46%", "#22c55e", 0.56),
            ("64%", "100%", "42%", "#84cc16", 0.24),
            ("98%", "72%", "32%", "#312e81", 0.38),
            ("2%", "84%", "24%", "#1e1b4b", 0.26),
        ],
    )
    shell = card_shell_layers(uid, CARD_WIDTH, height, spot_count=4)

    pill_defs = """<defs>
  <linearGradient id="pill-border" x1="0%" y1="50%" x2="100%" y2="50%">
    <stop offset="0%" stop-color="#4ade80" stop-opacity="0.95"/>
    <stop offset="22%" stop-color="#1d4d2b" stop-opacity="0.65"/>
    <stop offset="78%" stop-color="#1d4d2b" stop-opacity="0.65"/>
    <stop offset="100%" stop-color="#4ade80" stop-opacity="0.95"/>
  </linearGradient>
</defs>"""

    # Clean crisp 14x14 icon vectors centered inside a 26px dark circle
    github_icon = (
        '<path transform="translate(15, 15) scale(0.583)" fill="#e2e8f0" '
        'd="M12 0C5.37 0 0 5.37 0 12c0 5.31 3.435 9.795 8.205 11.385.6.105.825-.255.825-.57 '
        '0-.285-.015-1.23-.015-2.235-3.015.555-3.795-.735-4.035-1.41-.135-.345-.72-1.41-1.23-1.695'
        '-.42-.225-1.02-.78-.015-.795.945-.015 1.62.87 1.845 1.23 1.08 1.815 2.805 1.305 3.495.99'
        '.105-.78.42-1.305.765-1.605-2.67-.3-5.46-1.335-5.46-5.925 0-1.305.465-2.385 1.23-3.225'
        '-.12-.3-.54-1.53.12-3.18 0 0 1.005-.315 3.3 1.23.96-.27 1.98-.405 3-.405s2.04.135 3 .405'
        'c2.295-1.56 3.3-1.23 3.3-1.23.66 1.65.24 2.88.12 3.18.765.84 1.23 1.905 1.23 3.225 '
        '0 4.605-2.805 5.625-5.475 5.925.435.375.81 1.095.81 2.22 0 1.605-.015 2.895-.015 3.3 '
        '0 .315.225.69.825.57A12.02 12.02 0 0024 12c0-6.63-5.37-12-12-12z"/>'
    )
    linkedin_icon = (
        '<text x="22" y="26" text-anchor="middle" font-family="' + FONT_SANS + '" '
        'font-size="11.5" font-weight="800" fill="#e2e8f0">in</text>'
    )
    leetcode_icon = (
        '<path d="M 19.5 17.5 L 16 22 L 19.5 26.5 M 24.5 17.5 L 28 22 L 24.5 26.5 M 23 17 L 21 27" '
        'fill="none" stroke="#e2e8f0" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>'
    )
    email_icon = (
        '<rect x="15.5" y="17.5" width="13" height="9" rx="1.6" fill="none" '
        'stroke="#e2e8f0" stroke-width="1.4"/>'
        '<path d="M 16 18 L 22 22.8 L 28 18" fill="none" stroke="#e2e8f0" '
        'stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round"/>'
    )

    badges = [
        ("GitHub", f"@{data.username}", f"https://github.com/{data.username}", 156, github_icon),
        ("LinkedIn", "in/kevin-sebin", "https://www.linkedin.com/in/kevin-sebin", 164, linkedin_icon),
        ("LeetCode", "u/kevin_sebin", "https://leetcode.com/u/kevin_sebin", 160, leetcode_icon),
        ("Email", "kevseb2005@gmail.com", "mailto:kevseb2005@gmail.com", 214, email_icon),
    ]

    gap = 14
    total_w = sum(b[3] for b in badges) + gap * (len(badges) - 1)
    bx = (CARD_WIDTH - total_w) / 2.0
    by = 33

    pills_svg: list[str] = []
    for label, handle, href, pw, icon_svg in badges:
        pills_svg.append(
            f'<a href="{esc(href)}" target="_blank">\n'
            f'<g transform="translate({bx:.1f}, {by})">\n'
            f'  <rect x="0" y="0" width="{pw}" height="44" rx="22" '
            f'fill="#07110a" fill-opacity="0.92" stroke="url(#pill-border)" stroke-width="1.3"/>\n'
            f'  <circle cx="22" cy="22" r="12.5" fill="#132518" stroke="#22c55e" stroke-opacity="0.35" stroke-width="0.9"/>\n'
            f'  {icon_svg}\n'
            f'  <text x="42" y="18" font-family="{FONT_SANS}" font-size="9.5" fill="#84a38e">{esc(label)}</text>\n'
            f'  <text x="42" y="32" font-family="{FONT_MONO}" font-size="11" font-weight="600" fill="#4ade80">{esc(handle)}</text>\n'
            f"</g>\n"
            f"</a>"
        )
        bx += pw + gap

    body = "\n".join([defs, pill_defs, shell, *pills_svg])
    return svg_wrap(CARD_WIDTH, height, body)
