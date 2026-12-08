"""Zero-dependency GitHub REST + GraphQL data fetcher with resilient fallbacks."""

from __future__ import annotations

import base64
import json
import os
import re
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


FEATURED_REPO_DEFAULTS: list[dict[str, Any]] = [
    {
        "name": "music_stream",
        "url": "https://github.com/kevin-sebin/music_stream",
        "description": "Full-stack music streaming platform with scalable media delivery and playlists.",
        "topics": ["python", "fastapi", "streaming"],
        "stars": 0,
        "updated": "updated recently",
        "languages": [("Python", 78.0), ("TypeScript", 14.0), ("SQL", 8.0)],
    },
    {
        "name": "otp_saas_backend",
        "url": "https://github.com/kevin-sebin/otp_saas_backend",
        "description": "Multi-tenant OTP authentication API with token validation and PostgreSQL.",
        "topics": ["fastapi", "postgresql", "redis"],
        "stars": 0,
        "updated": "updated recently",
        "languages": [("Python", 86.0), ("PLpgSQL", 9.0), ("Dockerfile", 5.0)],
    },
    {
        "name": "sathyabama-bus-tracker",
        "url": "https://github.com/kevin-sebin/sathyabama-bus-tracker",
        "description": "Real-time campus transit API featuring live telemetry and role-based access.",
        "topics": ["backend", "realtime", "rbac"],
        "stars": 0,
        "updated": "updated recently",
        "languages": [("Python", 72.0), ("JavaScript", 20.0), ("HTML", 8.0)],
    },
    {
        "name": "emotion-detection-nlp",
        "url": "https://github.com/kevin-sebin/emotion-detection-nlp",
        "description": "Deep learning NLP pipeline for multi-class emotion classification on text.",
        "topics": ["nlp", "deep-learning", "pytorch"],
        "stars": 0,
        "updated": "updated recently",
        "languages": [("Python", 92.0), ("Jupyter Notebook", 8.0)],
    },
]


@dataclass
class RepoInfo:
    name: str
    url: str
    description: str
    topics: list[str]
    stars: int
    updated: str
    languages: list[tuple[str, float]]


@dataclass
class ProfileData:
    username: str
    display_name: str
    tagline: str
    quote: str
    avatar_data_uri: str | None
    total_stars: int
    total_contributions: int
    public_repos: int
    pull_requests: int
    calendar_weeks: list[list[int]]  # 53 columns x 7 rows of levels 0..4
    repos: list[RepoInfo]
    is_live: bool


def _http_get(url: str, headers: dict[str, str] | None = None, timeout: int = 12) -> bytes:
    req = urllib.request.Request(url, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def _github_headers(token: str | None) -> dict[str, str]:
    headers = {
        "User-Agent": "kevin-sebin-profile-generator",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def _get_json(url: str, token: str | None) -> Any:
    raw = _http_get(url, headers=_github_headers(token))
    return json.loads(raw.decode("utf-8"))


def _post_graphql(query: str, variables: dict[str, Any], token: str) -> dict[str, Any]:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    headers = _github_headers(token)
    headers["Content-Type"] = "application/json"
    req = urllib.request.Request(
        "https://api.github.com/graphql", data=payload, headers=headers, method="POST"
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def format_relative_time(iso_timestamp: str | None) -> str:
    """Convert ISO-8601 timestamp into concise relative age like 'updated 3d ago'."""
    if not iso_timestamp:
        return "updated recently"
    try:
        dt = datetime.fromisoformat(iso_timestamp.replace("Z", "+00:00"))
        delta = datetime.now(timezone.utc) - dt
        seconds = max(0, int(delta.total_seconds()))
        if seconds < 3600:
            return "updated just now"
        hours = seconds // 3600
        if hours < 24:
            return f"updated {hours}h ago"
        days = seconds // 86400
        if days < 30:
            return f"updated {days}d ago"
        months = days // 30
        if months < 12:
            return f"updated {months}mo ago"
        years = days // 365
        return f"updated {years}y ago"
    except ValueError:
        return "updated recently"


def _fetch_avatar_data_uri(avatar_url: str) -> str | None:
    try:
        sep = "&" if "?" in avatar_url else "?"
        sized_url = f"{avatar_url}{sep}s=200"
        req = urllib.request.Request(
            sized_url, headers={"User-Agent": "kevin-sebin-profile-generator"}
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            content_type = resp.headers.get("Content-Type", "image/png").split(";")[0].strip()
            raw = resp.read()
        encoded = base64.b64encode(raw).decode("ascii")
        return f"data:{content_type};base64,{encoded}"
    except Exception:
        return None


def _level_from_str(level_name: str) -> int:
    mapping = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    return mapping.get(level_name, 0)


def _fetch_graphql_stats(username: str, token: str) -> tuple[int, int, list[list[int]]]:
    query = """
    query($login: String!) {
      user(login: $login) {
        pullRequests(states: [OPEN, CLOSED, MERGED]) {
          totalCount
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    data = _post_graphql(query, {"login": username}, token)
    user = data["data"]["user"]
    pr_count = int(user["pullRequests"]["totalCount"])
    cal = user["contributionsCollection"]["contributionCalendar"]
    total_contribs = int(cal["totalContributions"])
    weeks: list[list[int]] = []
    for week in cal["weeks"][-53:]:
        col = [_level_from_str(day["contributionLevel"]) for day in week["contributionDays"]]
        while len(col) < 7:
            col.append(0)
        weeks.append(col[:7])
    while len(weeks) < 53:
        weeks.insert(0, [0] * 7)
    return total_contribs, pr_count, weeks


def _scrape_public_contributions(username: str) -> tuple[int, list[list[int]]] | None:
    """Fallback contribution calendar fetch when no GITHUB_TOKEN is available."""
    try:
        html_bytes = _http_get(
            f"https://github.com/users/{username}/contributions",
            headers={"User-Agent": "Mozilla/5.0"},
        )
        text = html_bytes.decode("utf-8", errors="ignore")
        total_match = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", text)
        total = int(total_match.group(1).replace(",", "")) if total_match else 0

        cells = re.findall(
            r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', text
        )
        if not cells:
            return None
        cells.sort(key=lambda item: item[0])
        weeks: list[list[int]] = []
        current_week: list[int] = []
        for date_str, lvl_str in cells:
            dt = datetime.strptime(date_str, "%Y-%m-%d")
            # GitHub calendar weeks run Sunday (0) .. Saturday (6)
            dow = (dt.weekday() + 1) % 7
            if dow == 0 and current_week:
                while len(current_week) < 7:
                    current_week.append(0)
                weeks.append(current_week[:7])
                current_week = []
            while len(current_week) < dow:
                current_week.append(0)
            current_week.append(int(lvl_str))
        if current_week:
            while len(current_week) < 7:
                current_week.append(0)
            weeks.append(current_week[:7])
        weeks = weeks[-53:]
        while len(weeks) < 53:
            weeks.insert(0, [0] * 7)
        return total, weeks
    except Exception:
        return None


def _default_calendar() -> list[list[int]]:
    """Deterministic fallback contribution grid used only when offline."""
    weeks: list[list[int]] = []
    for col in range(53):
        week: list[int] = []
        for row in range(7):
            seed = (col * 13 + row * 29 + (col ^ row) * 7) % 23
            if col < 2:
                lvl = 0 if seed % 3 else 1
            elif seed < 7:
                lvl = 0
            elif seed < 12:
                lvl = 1
            elif seed < 17:
                lvl = 2
            elif seed < 21:
                lvl = 3
            else:
                lvl = 4
            week.append(lvl)
        weeks.append(week)
    return weeks


def _fallback_profile(username: str) -> ProfileData:
    repos = [
        RepoInfo(
            name=item["name"],
            url=item["url"],
            description=item["description"],
            topics=list(item["topics"]),
            stars=int(item["stars"]),
            updated=item["updated"],
            languages=list(item["languages"]),
        )
        for item in FEATURED_REPO_DEFAULTS
    ]
    return ProfileData(
        username=username,
        display_name="Kevin Sebin",
        tagline="Software Engineer · Backend Developer · ML/LLM Researcher",
        quote="Building reliable software, exploring systems, and learning by shipping.",
        avatar_data_uri=None,
        total_stars=0,
        total_contributions=420,
        public_repos=12,
        pull_requests=18,
        calendar_weeks=_default_calendar(),
        repos=repos,
        is_live=False,
    )


def fetch_profile_data(username: str = "kevin-sebin") -> ProfileData:
    """Fetch live GitHub profile, repository, and contribution metrics."""
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    fallback = _fallback_profile(username)

    try:
        user_json = _get_json(f"https://api.github.com/users/{username}", token)
    except Exception:
        return fallback

    avatar_uri = _fetch_avatar_data_uri(
        user_json.get("avatar_url") or f"https://github.com/{username}.png"
    )
    public_repos = int(user_json.get("public_repos", fallback.public_repos))

    # Sum stars across all public owned repositories
    total_stars = 0
    try:
        page = 1
        while True:
            repos_page = _get_json(
                f"https://api.github.com/users/{username}/repos?per_page=100&type=owner&page={page}",
                token,
            )
            if not repos_page:
                break
            total_stars += sum(int(r.get("stargazers_count", 0)) for r in repos_page)
            if len(repos_page) < 100:
                break
            page += 1
    except Exception:
        total_stars = 0

    # Fetch featured repositories
    featured_repos: list[RepoInfo] = []
    for default_item in FEATURED_REPO_DEFAULTS:
        repo_name = default_item["name"]
        try:
            rj = _get_json(f"https://api.github.com/repos/{username}/{repo_name}", token)
            langs_raw = _get_json(
                f"https://api.github.com/repos/{username}/{repo_name}/languages", token
            )
            lang_total = sum(langs_raw.values()) if isinstance(langs_raw, dict) else 0
            if lang_total > 0:
                languages = sorted(
                    [(k, (v / lang_total) * 100.0) for k, v in langs_raw.items()],
                    key=lambda x: x[1],
                    reverse=True,
                )[:4]
            else:
                languages = list(default_item["languages"])

            topics = rj.get("topics") or []
            if not topics:
                topics = list(default_item["topics"])

            desc = (rj.get("description") or "").strip() or default_item["description"]
            featured_repos.append(
                RepoInfo(
                    name=repo_name,
                    url=rj.get("html_url") or default_item["url"],
                    description=desc,
                    topics=[str(t) for t in topics[:3]],
                    stars=int(rj.get("stargazers_count", 0)),
                    updated=format_relative_time(rj.get("pushed_at")),
                    languages=languages,
                )
            )
        except Exception:
            featured_repos.append(
                RepoInfo(
                    name=repo_name,
                    url=default_item["url"],
                    description=default_item["description"],
                    topics=list(default_item["topics"]),
                    stars=int(default_item["stars"]),
                    updated=default_item["updated"],
                    languages=list(default_item["languages"]),
                )
            )

    # Contributions and Pull Requests
    total_contributions = fallback.total_contributions
    calendar_weeks = fallback.calendar_weeks
    pull_requests = fallback.pull_requests

    if token:
        try:
            total_contributions, pull_requests, calendar_weeks = _fetch_graphql_stats(
                username, token
            )
        except Exception:
            pass
    else:
        scraped = _scrape_public_contributions(username)
        if scraped is not None:
            total_contributions, calendar_weeks = scraped
        try:
            pr_search = _get_json(
                f"https://api.github.com/search/issues?q=type:pr+author:{username}",
                None,
            )
            pull_requests = int(pr_search.get("total_count", pull_requests))
        except Exception:
            pass

    return ProfileData(
        username=username,
        display_name="Kevin Sebin",
        tagline="Software Engineer · Backend Developer · ML/LLM Researcher",
        quote="Building reliable software, exploring systems, and learning by shipping.",
        avatar_data_uri=avatar_uri,
        total_stars=total_stars,
        total_contributions=total_contributions,
        public_repos=public_repos,
        pull_requests=pull_requests,
        calendar_weeks=calendar_weeks,
        repos=featured_repos,
        is_live=True,
    )
