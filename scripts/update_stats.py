#!/usr/bin/env python3
"""Update GitHub telemetry numbers inside dark_mode.svg and light_mode.svg."""

import json
import os
import re
import sys
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "Kryzentop")
TOKEN = os.environ.get("GH_PAT") or os.environ.get("GITHUB_TOKEN")

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    repositories(ownerAffiliations: OWNER, first: 100) {
      totalCount
      nodes {
        isPrivate
        stargazerCount
      }
    }
    starredRepositories {
      totalCount
    }
    contributionsCollection {
      contributionCalendar {
        totalContributions
      }
    }
  }
}
"""


def fetch_stats() -> dict:
    if not TOKEN:
        raise RuntimeError("Missing GITHUB_TOKEN or GH_PAT environment variable.")

    payload = json.dumps({
        "query": GRAPHQL_QUERY,
        "variables": {"login": USERNAME},
    }).encode("utf-8")

    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {TOKEN}",
            "Content-Type": "application/json",
            "User-Agent": f"{USERNAME}-profile-updater",
        },
        method="POST",
    )

    with urllib.request.urlopen(req, timeout=20) as resp:
        body = json.loads(resp.read().decode("utf-8"))

    if "errors" in body:
        raise RuntimeError(f"GraphQL error: {body['errors']}")

    user = body["data"]["user"]
    nodes = user["repositories"]["nodes"]
    total_repos = user["repositories"]["totalCount"]
    private_repos = sum(1 for r in nodes if r["isPrivate"])
    public_repos = total_repos - private_repos
    stars_earned = sum(r["stargazerCount"] for r in nodes)
    starred = user["starredRepositories"]["totalCount"]
    contributions = user["contributionsCollection"]["contributionCalendar"]["totalContributions"]

    return {
        "repos_total": f"{total_repos:,}",
        "repos_detail": f"({public_repos} public · {private_repos} private)",
        "contributions": f"{contributions:,}",
        "stars_earned": f"{stars_earned:,}",
        "starred": f"{starred:,}",
    }


def replace_tspan(svg: str, element_id: str, new_value: str) -> str:
    pattern = rf'(<tspan\s+id="{re.escape(element_id)}"[^>]*>)(.*?)(</tspan>)'
    updated, count = re.subn(pattern, rf"\g<1>{new_value}\g<3>", svg, count=1)
    if count != 1:
        raise ValueError(f"Could not find unique tspan id='{element_id}'")
    return updated


def main() -> int:
    stats = fetch_stats()
    root = Path(__file__).resolve().parent.parent
    svg_files = [root / "assets" / "dark_mode.svg", root / "assets" / "light_mode.svg"]

    for svg_path in svg_files:
        content = svg_path.read_text(encoding="utf-8")
        content = replace_tspan(content, "stat-repos-total", stats["repos_total"])
        content = replace_tspan(content, "stat-repos-detail", stats["repos_detail"])
        content = replace_tspan(content, "stat-contributions", stats["contributions"])
        content = replace_tspan(content, "stat-stars-earned", stats["stars_earned"])
        content = replace_tspan(content, "stat-starred", stats["starred"])
        svg_path.write_text(content, encoding="utf-8")
        print(f"Updated {svg_path.name}: {stats}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
