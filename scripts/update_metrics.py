"""Render a public-only GitHub repository dashboard as an accessible SVG."""
from __future__ import annotations
import argparse
import os
from collections import Counter
from datetime import date, timezone, datetime
from html import escape
import json
from pathlib import Path
import urllib.request

USER = "atul-dhital"
ROOT = Path(__file__).resolve().parents[1]
MAX_PAGES = 20
COLORS = ["#5EEAD4", "#60A5FA", "#C4B5FD", "#FBBF24", "#F9A8D4", "#94A3B8"]


def fetch_public_repos() -> list[dict]:
    repos = []
    for page in range(1, MAX_PAGES + 1):
        url = f"https://api.github.com/users/{USER}/repos?type=owner&per_page=100&page={page}"
        req = urllib.request.Request(url, headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "atul-dhital-public-profile-metrics",
            "X-GitHub-Api-Version": "2022-11-28",
        })
        # Use the repository-scoped Actions token to avoid shared runner rate limits.
        if token := os.getenv("GH_TOKEN"):
            req.add_header("Authorization", "Bearer " + token)
        with urllib.request.urlopen(req, timeout=30) as response:
            batch = json.load(response)
        if not isinstance(batch, list):
            raise ValueError("GitHub did not return a repository list")
        repos.extend(batch)
        if len(batch) < 100:
            return repos
    raise RuntimeError("Pagination limit reached; refusing to publish incomplete metrics")


def summarize(repos: list[dict]) -> dict:
    visible = [r for r in repos if r.get("visibility") == "public"
               and r.get("name", "").lower() != USER.lower()
               and r.get("owner", {}).get("login", USER).lower() == USER.lower()]
    originals = [r for r in visible if not r.get("fork", False)]
    languages = Counter(r.get("language") or "Unclassified" for r in originals)
    ranked = sorted(languages.items(), key=lambda item: (-item[1], item[0].lower()))
    bars = ranked[:5]
    if len(ranked) > 5:
        bars.append(("Other", sum(n for _, n in ranked[5:])))
    return {
        "total": len(visible), "originals": len(originals),
        "forks": len(visible) - len(originals), "languages": bars,
    }


def render_svg(summary: dict, day: str) -> str:
    total, originals, forks = [summary[k] for k in ("total", "originals", "forks")]
    parts = [f'''<svg xmlns="http://www.w3.org/2000/svg" width="900" height="296" viewBox="0 0 900 296" role="img" aria-labelledby="title desc">
<title id="title">Public GitHub repository activity</title>
<desc id="desc">{total} public repositories, {originals} non-fork repositories, {forks} forks. Primary language distribution by repository count.</desc>
<rect x="1" y="1" width="898" height="294" rx="18" fill="#0B1220" stroke="#354C66"/>
<g font-family="ui-sans-serif,system-ui,-apple-system,Segoe UI,Arial,sans-serif" fill="#E2E8F0">
<text x="25" y="34" font-size="16" font-weight="700">Public repositories</text>
<text x="875" y="34" text-anchor="end" font-size="12" fill="#9FB2C9">Snapshot · {escape(day)}</text>
<rect x="24" y="51" width="347" height="221" rx="12" fill="#132034" stroke="#314964"/>
<rect x="386" y="51" width="490" height="221" rx="12" fill="#132034" stroke="#314964"/>
<text x="44" y="78" font-size="13" font-weight="600" fill="#A7BCD3">REPOSITORY FOOTPRINT</text>
<text x="44" y="137" font-size="52" font-weight="700" fill="#5EEAD4">{total:,}</text>
<text x="44" y="160" font-size="13" fill="#B8C9DA">Public repositories (owned)</text>
<path d="M44 178h307" stroke="#314964"/>
<text x="44" y="213" font-size="26" font-weight="700" fill="#F8FAFC">{originals:,}</text>
<text x="44" y="234" font-size="13" fill="#B8C9DA">Non-fork repos</text>
<text x="221" y="213" font-size="26" font-weight="700" fill="#F8FAFC">{forks:,}</text>
<text x="221" y="234" font-size="13" fill="#B8C9DA">Forks</text>
<text x="44" y="256" font-size="11" fill="#9FB2C9">Excludes the profile repository itself.</text>
<text x="407" y="78" font-size="13" font-weight="600" fill="#A7BCD3">PRIMARY LANGUAGES · NON-FORK REPOSITORIES</text>''']
    bars = summary["languages"]
    max_count = max((n for _, n in bars), default=1)
    for i, (lang, count) in enumerate(bars):
        y = 99 + i * 26
        # SVG escape and limit long labels to preserve layout.
        label = lang if len(lang) <= 17 else lang[:16] + "…"
        length = round(count / max_count * 225, 1)
        parts.append(f'<text x="407" y="{y+10}" font-size="12" fill="#E2E8F0">{escape(label)}</text>'
                     f'<rect x="555" y="{y}" width="225" height="10" rx="5" fill="#243950"/>'
                     f'<rect x="555" y="{y}" width="{length}" height="10" rx="5" fill="{COLORS[i]}"/>'
                     f'<text x="852" y="{y+10}" font-size="12" text-anchor="end" fill="#E2E8F0">{count}</text>')
    if not bars:
        parts.append('<text x="407" y="115" font-size="13" fill="#B8C9DA">No original public repositories yet.</text>')
    parts.append('<text x="407" y="256" font-size="11" fill="#9FB2C9">Counts repositories, not code volume or skill level.</text></g></svg>')
    return "\n".join(parts) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", type=Path, help="Use a local public-only JSON fixture for offline tests")
    parser.add_argument("--date", type=date.fromisoformat, help="Override snapshot date for deterministic tests")
    parser.add_argument("--output", type=Path, default=ROOT / "assets/public-metrics.svg")
    args = parser.parse_args()
    repos = json.loads(args.snapshot.read_text(encoding="utf-8")) if args.snapshot else fetch_public_repos()
    day = (args.date or datetime.now(timezone.utc).date()).isoformat()
    svg = render_svg(summarize(repos), day)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
