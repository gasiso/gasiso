#!/usr/bin/env python3
"""Self-updating GitHub Profile README & local SVG stats generator for gasiso."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_ACTOR_OVERRIDE", "gasiso")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_PATH = ROOT / "scripts" / "README.template.md"
README_PATH = ROOT / "README.md"
ASSETS_DIR = ROOT / "assets"

FEATURED_ORDER = [
    "Mega-Quant",
    "FunnelCraft",
    "chronos",
    "CoffeeAwake",
    "WinUpdateCLI",
    "AIO-Runtime-Installer",
    "md2pdf",
]

PROJECT_METADATA: dict[str, dict[str, str]] = {
    "Mega-Quant": {
        "emoji": "🎲",
        "title": "Mega Quant",
        "description": (
            "Quantitative Python system for Mega-Sena randomness auditing, empirical Brazilian "
            "parimutuel crowding econometrics (Caixa 2009–2026), and combinatorial portfolio optimization."
        ),
    },
    "FunnelCraft": {
        "emoji": "🔀",
        "title": "FunnelCraft Studio",
        "description": (
            "Visual marketing funnel architect with optional DAG financial simulator, "
            "topological auto-layout, 13 templates, and 7 export formats — 100% browser-based."
        ),
    },
    "chronos": {
        "emoji": "⏱️",
        "title": "Chronos",
        "description": (
            "Modern desktop time-management suite built with React, TypeScript, Vite, and Electron. "
            "Includes timers, world clocks, alarms, counters, and usage stats."
        ),
    },
    "CoffeeAwake": {
        "emoji": "☕",
        "title": "CoffeeAwake",
        "description": (
            "Ultra-lightweight native C# tray utility that keeps Windows awake cleanly via "
            "<code>SetThreadExecutionState</code> — no admin rights or fake keystrokes."
        ),
    },
    "WinUpdateCLI": {
        "emoji": "🔄",
        "title": "WinUpdateCLI",
        "description": (
            "Robust PowerShell CLI for Windows Update powered by the native COM API, "
            "supporting interactive menus and silent unattended installs."
        ),
    },
    "AIO-Runtime-Installer": {
        "emoji": "📦",
        "title": "AIO Runtime Installer",
        "description": (
            "Smart PowerShell tool using WinGet and DISM to scan Windows PCs and "
            "silently install essential runtimes (Visual C++, .NET, DirectX, and more)."
        ),
    },
    "md2pdf": {
        "emoji": "📄",
        "title": "md2pdf",
        "description": (
            "High-precision Markdown-to-PDF engine built in Python and powered by Typst, "
            "producing editorial-quality documents with clean themes."
        ),
    },
}

LANGUAGE_COLORS: dict[str, str] = {
    "JavaScript": "#f1e05a",
    "TypeScript": "#3178c6",
    "PowerShell": "#5391fe",
    "C#": "#22c55e",
    "Python": "#3b82f6",
    "HTML": "#f97316",
    "CSS": "#a855f7",
    "Shell": "#4ade80",
    "Inno Setup": "#38bdf8",
}
DEFAULT_LANG_COLOR = "#60a5fa"


def github_get(url: str) -> object:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_public_repos() -> list[dict]:
    repos: list[dict] = []
    page = 1
    while True:
        url = (
            f"https://api.github.com/users/{USERNAME}/repos"
            f"?type=owner&sort=updated&per_page=100&page={page}"
        )
        batch = github_get(url)
        if not isinstance(batch, list) or not batch:
            break
        for repo in batch:
            if repo.get("private") or repo.get("fork"):
                continue
            if repo.get("name", "").lower() == USERNAME.lower():
                continue
            repos.append(repo)
        if len(batch) < 100:
            break
        page += 1
    return repos


def fetch_language_bytes(repos: list[dict]) -> dict[str, int]:
    totals: dict[str, int] = {}
    for repo in repos:
        lang_url = repo.get("languages_url")
        if not lang_url:
            continue
        try:
            lang_map = github_get(lang_url)
            if isinstance(lang_map, dict):
                for lang, num_bytes in lang_map.items():
                    if isinstance(num_bytes, int) and num_bytes > 0:
                        totals[lang] = totals.get(lang, 0) + num_bytes
        except urllib.error.URLError:
            fallback_lang = repo.get("language")
            if fallback_lang:
                totals[fallback_lang] = totals.get(fallback_lang, 0) + 1
    return totals


def sort_repos(repos: list[dict]) -> list[dict]:
    order_map = {name.lower(): idx for idx, name in enumerate(FEATURED_ORDER)}

    def key_fn(repo: dict) -> tuple[int, int, str]:
        name = repo.get("name", "")
        rank = order_map.get(name.lower(), len(FEATURED_ORDER))
        stars = int(repo.get("stargazers_count", 0))
        pushed = repo.get("pushed_at", "")
        # Lower rank first; among unpinned repos, sort by stars desc then pushed_at desc
        inv_pushed = "".join(chr(255 - ord(c)) for c in pushed)
        return (rank, -stars, inv_pushed)

    return sorted(repos, key=key_fn)


def format_project_cell(repo: dict) -> str:
    name = repo.get("name", "")
    url = repo.get("html_url", f"https://github.com/{USERNAME}/{name}")
    homepage = (repo.get("homepage") or "").strip()
    meta = PROJECT_METADATA.get(name, {})
    emoji = meta.get("emoji", "🚀")
    title = meta.get("title", name)
    desc = meta.get("description") or (repo.get("description") or "").strip()
    if not desc:
        desc = "Open-source utility built to streamline everyday workflows."

    lang = repo.get("language") or "Code"
    stars = int(repo.get("stargazers_count", 0))

    chips = [f"<code>{html.escape(lang)}</code>"]
    if stars > 0:
        chips.append(f"<code>★ {stars}</code>")
    if homepage.startswith("http"):
        chips.append(f'<a href="{html.escape(homepage)}"><code>🌐 Live Demo</code></a>')
    meta_line = " &nbsp; ".join(chips)

    return (
        '    <td width="50%" valign="top">\n'
        f'      <b><a href="{html.escape(url)}">{emoji} {html.escape(title)}</a></b><br>\n'
        f'      <sub>{meta_line}</sub><br><br>\n'
        f'      {desc}\n'
        '    </td>'
    )


def build_projects_table(repos: list[dict]) -> str:
    rows: list[str] = ["<table>"]
    for i in range(0, len(repos), 2):
        rows.append("  <tr>")
        rows.append(format_project_cell(repos[i]))
        if i + 1 < len(repos):
            rows.append(format_project_cell(repos[i + 1]))
        else:
            rows.append('    <td width="50%" valign="top"></td>')
        rows.append("  </tr>")
    rows.append("</table>")
    return "\n".join(rows)


def render_overview_svg(repos: list[dict], lang_totals: dict[str, int], sync_date: str) -> str:
    total_repos = len(repos)
    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
    total_forks = sum(int(r.get("forks_count", 0)) for r in repos)
    live_demos = sum(1 for r in repos if (r.get("homepage") or "").strip().startswith("http"))
    top_lang = max(lang_totals.items(), key=lambda kv: kv[1])[0] if lang_totals else "C# / PowerShell"
    latest_repo = max(repos, key=lambda r: r.get("pushed_at", ""))["name"] if repos else "FunnelCraft"

    second_row = (
        ("Total Stars Earned", str(total_stars), "#fbbf24")
        if total_stars > 0
        else ("Languages & Formats", f"{len(lang_totals)} tracked", "#fbbf24")
    )
    fourth_row = (
        ("Live Web Apps / Forks", f"{live_demos} live · {total_forks} forks", "#a78bfa")
        if total_forks > 0
        else ("Live Web Apps", f"{live_demos} on GitHub Pages", "#a78bfa")
    )

    stats = [
        ("Public Repositories", str(total_repos), "#38bdf8"),
        second_row,
        ("Primary Stack Lead", top_lang, "#34d399"),
        fourth_row,
    ]

    row_svg = []
    y = 78
    for label, value, dot_color in stats:
        row_svg.append(
            f'<circle cx="28" cy="{y - 4}" r="4.5" fill="{dot_color}"/>'
            f'<text x="42" y="{y}" font-size="13.5" fill="#94a3b8" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">{html.escape(label)}</text>'
            f'<text x="452" y="{y}" font-size="14" font-weight="700" text-anchor="end" fill="#f8fafc" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">{html.escape(value)}</text>'
        )
        y += 30

    return f'''<svg width="480" height="225" viewBox="0 0 480 225" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Gabriel GitHub Overview">
  <defs>
    <linearGradient id="ov-accent" x1="0" y1="0" x2="480" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0ea5e9"/>
      <stop offset="50%" stop-color="#6366f1"/>
      <stop offset="100%" stop-color="#8b5cf6"/>
    </linearGradient>
    <clipPath id="ov-clip">
      <rect x="0.5" y="0.5" width="479" height="224" rx="14"/>
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" width="479" height="224" rx="14" fill="#0d1117" stroke="#30363d"/>
  <rect x="0" y="0" width="480" height="4" fill="url(#ov-accent)" clip-path="url(#ov-clip)"/>
  <text x="24" y="38" font-size="16" font-weight="700" fill="#f8fafc" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">GitHub Engineering Snapshot</text>
  <rect x="368" y="21" width="88" height="22" rx="11" fill="#161b22" stroke="#30363d"/>
  <text x="412" y="36" font-size="11" font-weight="600" text-anchor="middle" fill="#38bdf8" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">@{html.escape(USERNAME)}</text>
  <line x1="24" y1="53" x2="456" y2="53" stroke="#21262d"/>
  {"".join(row_svg)}
  <line x1="24" y1="190" x2="456" y2="190" stroke="#21262d"/>
  <text x="24" y="209" font-size="11.5" fill="#64748b" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">Latest push: {html.escape(latest_repo)}</text>
  <text x="456" y="209" font-size="11.5" text-anchor="end" fill="#64748b" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">Synced {html.escape(sync_date)}</text>
</svg>
'''


def render_languages_svg(lang_totals: dict[str, int]) -> str:
    sorted_langs = sorted(lang_totals.items(), key=lambda kv: kv[1], reverse=True)
    top_n = sorted_langs[:5]
    other_bytes = sum(v for _, v in sorted_langs[5:])
    if other_bytes > 0:
        top_n.append(("Other", other_bytes))

    total_bytes = sum(v for _, v in top_n) or 1

    # Stacked horizontal bar (width 432 from x=24 to x=456)
    bar_width = 432.0
    bar_segments = []
    cur_x = 24.0
    for idx, (lang, num_bytes) in enumerate(top_n):
        seg_w = (num_bytes / total_bytes) * bar_width
        if idx == len(top_n) - 1:
            seg_w = max(2.0, (24.0 + bar_width) - cur_x)
        color = "#64748b" if lang == "Other" else LANGUAGE_COLORS.get(lang, DEFAULT_LANG_COLOR)
        bar_segments.append(
            f'<rect x="{cur_x:.2f}" y="68" width="{seg_w:.2f}" height="10" fill="{color}"/>'
        )
        cur_x += seg_w

    # Two-column legend below stacked bar
    legend_svg = []
    for idx, (lang, num_bytes) in enumerate(top_n):
        pct = (num_bytes / total_bytes) * 100.0
        col = idx % 2
        row = idx // 2
        lx = 28 if col == 0 else 258
        rx = 226 if col == 0 else 456
        ly = 108 + row * 31
        color = "#64748b" if lang == "Other" else LANGUAGE_COLORS.get(lang, DEFAULT_LANG_COLOR)
        legend_svg.append(
            f'<circle cx="{lx}" cy="{ly - 4}" r="5" fill="{color}"/>'
            f'<text x="{lx + 13}" y="{ly}" font-size="13" font-weight="600" fill="#e2e8f0" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">{html.escape(lang)}</text>'
            f'<text x="{rx}" y="{ly}" font-size="12.5" text-anchor="end" fill="#94a3b8" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">{pct:.1f}%</text>'
        )

    return f'''<svg width="480" height="225" viewBox="0 0 480 225" fill="none" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Top Languages Breakdown">
  <defs>
    <linearGradient id="lang-accent" x1="0" y1="0" x2="480" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#8b5cf6"/>
      <stop offset="50%" stop-color="#0ea5e9"/>
      <stop offset="100%" stop-color="#10b981"/>
    </linearGradient>
    <clipPath id="lang-clip">
      <rect x="0.5" y="0.5" width="479" height="224" rx="14"/>
    </clipPath>
    <clipPath id="bar-clip">
      <rect x="24" y="68" width="432" height="10" rx="5"/>
    </clipPath>
  </defs>
  <rect x="0.5" y="0.5" width="479" height="224" rx="14" fill="#0d1117" stroke="#30363d"/>
  <rect x="0" y="0" width="480" height="4" fill="url(#lang-accent)" clip-path="url(#lang-clip)"/>
  <text x="24" y="38" font-size="16" font-weight="700" fill="#f8fafc" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">Most Used Languages</text>
  <text x="456" y="37" font-size="11.5" text-anchor="end" fill="#94a3b8" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">Across public codebases</text>
  <line x1="24" y1="53" x2="456" y2="53" stroke="#21262d"/>
  <g clip-path="url(#bar-clip)">
    {"".join(bar_segments)}
  </g>
  {"".join(legend_svg)}
  <line x1="24" y1="190" x2="456" y2="190" stroke="#21262d"/>
  <text x="24" y="209" font-size="11.5" fill="#64748b" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">Measured directly from GitHub Linguist API</text>
  <text x="456" y="209" font-size="11.5" text-anchor="end" fill="#34d399" font-family="system-ui,-apple-system,Segoe UI,Helvetica,Arial,sans-serif">Self-hosted SVG</text>
</svg>
'''


def main() -> None:
    repos = sort_repos(fetch_public_repos())
    lang_totals = fetch_language_bytes(repos)
    sync_date = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")

    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    (ASSETS_DIR / "profile-overview.svg").write_text(
        render_overview_svg(repos, lang_totals, sync_date), encoding="utf-8"
    )
    (ASSETS_DIR / "top-languages.svg").write_text(
        render_languages_svg(lang_totals), encoding="utf-8"
    )

    template = TEMPLATE_PATH.read_text(encoding="utf-8")
    rendered = (
        template.replace("{{PROJECTS_TABLE}}", build_projects_table(repos))
        .replace("{{LAST_SYNC_LABEL}}", f"Updated {sync_date}")
    )
    README_PATH.write_text(rendered, encoding="utf-8")
    print(f"Updated README.md + SVG assets for {len(repos)} public repositories ({sync_date}).")


if __name__ == "__main__":
    main()
