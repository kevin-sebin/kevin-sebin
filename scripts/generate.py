"""Entry point to generate all self-contained profile SVG cards."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scripts.cards import (
    render_footer_card,
    render_header_card,
    render_projects_card,
    render_snake_card,
    render_stats_card,
)
from scripts.github_client import fetch_profile_data


def generate_all(username: str, out_dir: Path) -> None:
    """Fetch profile data and write all 5 SVG assets."""
    out_dir.mkdir(parents=True, exist_ok=True)
    data = fetch_profile_data(username)

    cards = {
        "header.svg": render_header_card(data),
        "projects.svg": render_projects_card(data),
        "snake.svg": render_snake_card(data),
        "stats.svg": render_stats_card(data),
        "footer.svg": render_footer_card(data),
    }

    for filename, content in cards.items():
        target = out_dir / filename
        target.write_text(content, encoding="utf-8")
        print(f"Generated {target} ({len(content):,} bytes)")

    mode = "LIVE GitHub data" if data.is_live else "offline fallback defaults"
    print(
        f"Summary [{mode}] -> stars={data.total_stars}, "
        f"contributions={data.total_contributions}, "
        f"repos={data.public_repos}, prs={data.pull_requests}"
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate self-contained neon-green GitHub profile SVG cards."
    )
    parser.add_argument("--username", default="kevin-sebin", help="GitHub username")
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).resolve().parent.parent / "assets",
        help="Output directory for generated SVGs",
    )
    args = parser.parse_args()
    generate_all(args.username, args.out_dir)


if __name__ == "__main__":
    main()
