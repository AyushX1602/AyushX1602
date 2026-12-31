"""Generate Pixel Studio profile SVGs (dark + light modes) from live GitHub data."""

from __future__ import annotations

import base64
import hashlib
import html
import json
import os
import urllib.request
from datetime import UTC, datetime

USERNAME = os.environ.get("GITHUB_USERNAME", "AyushX1602")
SHOWCASE_REPOS = ["Real-Chain", "Emerge-AI", "Recursia-Dx-ML-", "Secound_Brain"]

# 5x7 crisp pixel-bitmap font for retro headings, nameplate, and HUD numbers.
PIXEL_FONT: dict[str, tuple[str, ...]] = {
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("00110", "01000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00010", "01100"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    ">": ("10000", "01000", "00100", "00010", "00100", "01000", "10000"),
    ",": ("00000", "00000", "00000", "00000", "00000", "00100", "01000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "00100", "00000"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}

PALETTES = {
    "dark": {
        "card_bg": "#0e131d",
        "card_border": "#222b3a",
        "text_main": "#f0f6fc",
        "text_sub": "#c9d1d9",
        "text_muted": "#7d8590",
        "accent": "#22c55e",
        "accent_dim": "#3fb950",
        "rule": "#222b3a",
        "heat": ("#161b22", "#0e4429", "#006d32", "#26a641", "#39d353"),
        "wall_a": "#161c26",
        "wall_b": "#121720",
        "floor_a": "#4a2c18",
        "floor_b": "#3b2212",
        "floor_line": "#28160b",
        "avatar_frame": "#e6edf3",
    },
    "light": {
        "card_bg": "#f6f8fa",
        "card_border": "#d0d7de",
        "text_main": "#1f2328",
        "text_sub": "#32383f",
        "text_muted": "#656d76",
        "accent": "#1a7f37",
        "accent_dim": "#1a7f37",
        "rule": "#d8dee4",
        "heat": ("#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39"),
        "wall_a": "#e9e3d5",
        "wall_b": "#dfd8c8",
        "floor_a": "#a47148",
        "floor_b": "#8c5c37",
        "floor_line": "#6c4324",
        "avatar_frame": "#1f2328",
    },
}

LANG_META = {
    "JavaScript": ("JS", "#f7df1e", "#111827"),
    "TypeScript": ("TS", "#3178c6", "#ffffff"),
    "Python": ("PY", "#3776ab", "#ffd43b"),
    "Solidity": ("SOL", "#627eea", "#ffffff"),
    "HTML": ("HTML", "#e34f26", "#ffffff"),
    "CSS": ("CSS", "#264de4", "#ffffff"),
    "Go": ("GO", "#00add8", "#ffffff"),
    "Rust": ("RS", "#dea584", "#111827"),
}

CARD_THEMES = [
    ("#26220e", "#d4a017", "#facc15"),
    ("#0f1f36", "#2563eb", "#60a5fa"),
    ("#26220e", "#ca8a04", "#eab308"),
    ("#0f1f36", "#2563eb", "#60a5fa"),
]


def pixel_text_path(text: str, x: float, y: float, px: float, color: str, spacing: float = 1.0) -> str:
    """Render crisp bitmap pixel glyphs as a single compact SVG <path>."""
    parts: list[str] = []
    cursor_x = x
    for ch in text.upper():
        glyph = PIXEL_FONT.get(ch, PIXEL_FONT[" "])
        for row_idx, row in enumerate(glyph):
            for col_idx, bit in enumerate(row):
                if bit == "1":
                    rx = cursor_x + col_idx * px
                    ry = y + row_idx * px
                    parts.append(f"M{rx:.1f},{ry:.1f}h{px:.1f}v{px:.1f}h-{px:.1f}z")
        cursor_x += (5 + spacing) * px
    if not parts:
        return ""
    return f'<path d="{"".join(parts)}" fill="{color}"/>'


def pixel_text_width(text: str, px: float, spacing: float = 1.0) -> float:
    if not text:
        return 0.0
    return (len(text) * (5 + spacing) - spacing) * px


def fetch_github_data(token: str) -> dict:
    """Fetch live user stats, commits, and 26-week contribution calendar."""
    query = """query($login: String!) {
      user(login: $login) {
        name
        location
        avatarUrl
        followers { totalCount }
        publicRepos: repositories(first: 100, ownerAffiliations: OWNER, isFork: false, privacy: PUBLIC, orderBy: {field: PUSHED_AT, direction: DESC}) {
          totalCount
          nodes {
            name
            stargazerCount
            description
            url
            primaryLanguage { name color }
            defaultBranchRef {
              target {
                ... on Commit {
                  history(first: 4) {
                    nodes { messageHeadline }
                  }
                }
              }
            }
          }
        }
        pullRequests(states: [OPEN, CLOSED, MERGED]) { totalCount }
        contributionsCollection {
          totalCommitContributions
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                contributionLevel
              }
            }
          }
        }
      }
    }"""
    payload = json.dumps({"query": query, "variables": {"login": USERNAME}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "pixel-studio-generator",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    if "errors" in data:
        raise RuntimeError(f"GraphQL error: {data['errors']}")
    return data["data"]["user"]


def fetch_avatar_data_uri(url: str) -> str:
    sep = "&" if "?" in url else "?"
    req = urllib.request.Request(f"{url}{sep}s=160", headers={"User-Agent": "pixel-studio-generator"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read()
    return "data:image/png;base64," + base64.b64encode(raw).decode("ascii")


def compute_streaks(weeks: list[dict]) -> tuple[int, int]:
    days = [d for w in weeks for d in w["contributionDays"]]
    best, cur, tmp = 0, 0, 0
    for day in days:
        if day["contributionCount"] > 0:
            tmp += 1
            if tmp > best:
                best = tmp
        else:
            tmp = 0
    check = days[:-1] if days and days[-1]["contributionCount"] == 0 else days
    for day in reversed(check):
        if day["contributionCount"] > 0:
            cur += 1
        else:
            break
    return cur, best


def level_index(level: str) -> int:
    return {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }.get(level, 0)


def truncate(text: str, limit: int) -> str:
    text = " ".join((text or "").split())
    if len(text) <= limit:
        return text
    return text[: limit - 3].rstrip() + "..."


def wrap_lines(text: str, width: int, max_lines: int) -> list[str]:
    words = (text or "").split()
    if not words:
        return []
    lines: list[str] = []
    cur = ""
    for w in words:
        cand = f"{cur} {w}".strip()
        if len(cand) <= width:
            cur = cand
        else:
            lines.append(cur)
            cur = w
            if len(lines) == max_lines:
                break
    if cur and len(lines) < max_lines:
        lines.append(cur)
    if len(lines) == max_lines and len(" ".join(words)) > sum(len(x) for x in lines) + len(lines) - 1:
        lines[-1] = truncate(lines[-1], width)
    return lines


def identicon_rects(seed_name: str, x0: float, y0: float, cell: float, fill_dark: str, fill_bright: str) -> str:
    """5x5 symmetric pixel identicon sprite matching GitHub/Pixel Studio card sprites."""
    digest = hashlib.sha256(seed_name.encode("utf-8")).digest()
    out: list[str] = []
    for row in range(5):
        for col in range(3):
            b = digest[row * 3 + col]
            if b % 2 == 0 or (row in (1, 2, 3) and col == 1 and b % 3 != 0):
                color = fill_bright if b % 4 == 0 else fill_dark
                for mirror_col in ({col, 4 - col}):
                    rx = x0 + mirror_col * cell
                    ry = y0 + row * cell
                    out.append(f'<rect x="{rx:.1f}" y="{ry:.1f}" width="{cell - 1:.1f}" height="{cell - 1:.1f}" fill="{color}" rx="1"/>')
    return "".join(out)


def build_pixel_room(user: dict, mode: str) -> str:
    p = PALETTES[mode]
    repos = user["publicRepos"]["nodes"]
    commits: list[str] = []
    for r in repos:
        hist = ((r.get("defaultBranchRef") or {}).get("target") or {}).get("history", {}).get("nodes", [])
        for h in hist[:2]:
            msg = truncate(f"{r['name']}: {h['messageHeadline']}", 36)
            commits.append(msg)
        if len(commits) >= 8:
            break
    while len(commits) < 6:
        commits.append("AyushX1602: shipping open source")

    # Determine daytime vs nighttime by current IST hour (UTC+5:30)
    ist_hour = (datetime.now(UTC).hour + 5) % 24
    is_day = 6 <= ist_hour < 19

    # Wall vertical pixel stripes
    stripes = "".join(
        f'<rect x="{x}" y="0" width="20" height="332" fill="{p["wall_a"] if (x // 20) % 2 == 0 else p["wall_b"]}"/>'
        for x in range(0, 800, 20)
    )
    # Wood floorboards
    floor = (
        f'<rect x="0" y="332" width="800" height="76" fill="{p["floor_a"]}"/>'
        f'<rect x="0" y="356" width="800" height="24" fill="{p["floor_b"]}"/>'
        f'<rect x="0" y="382" width="800" height="26" fill="{p["floor_a"]}"/>'
        f'<path d="M0,332 H800 M0,356 H800 M0,382 H800 M160,332 V356 M460,332 V356 M680,332 V356 '
        f'M90,356 V382 M320,356 V382 M590,356 V382 M220,382 V408 M510,382 V408" '
        f'stroke="{p["floor_line"]}" stroke-width="2"/>'
    )

    # Window sky (daytime sun+clouds or nighttime moon+stars)
    if is_day:
        sky = (
            '<rect x="44" y="68" width="128" height="106" fill="#5da9e9"/>'
            '<rect x="44" y="138" width="128" height="36" fill="#76b9f0"/>'
            '<g><rect x="132" y="84" width="22" height="22" fill="#facc15"/>'
            '<rect x="128" y="88" width="30" height="14" fill="#facc15"/>'
            '<rect x="136" y="80" width="14" height="30" fill="#facc15"/>'
            '<rect x="135" y="87" width="16" height="16" fill="#fef08a"/></g>'
            '<g>'
            '<animateTransform attributeName="transform" type="translate" values="0,0;10,0;0,0" dur="14s" repeatCount="indefinite"/>'
            '<rect x="60" y="96" width="38" height="12" fill="#ffffff"/>'
            '<rect x="68" y="88" width="22" height="10" fill="#ffffff"/>'
            '<rect x="116" y="120" width="34" height="10" fill="#ffffff" opacity="0.9"/>'
            '<rect x="122" y="114" width="18" height="8" fill="#ffffff" opacity="0.9"/>'
            '</g>'
        )
    else:
        sky = (
            '<rect x="44" y="68" width="128" height="106" fill="#0f172a"/>'
            '<rect x="132" y="82" width="18" height="20" fill="#fef08a"/>'
            '<rect x="140" y="82" width="12" height="16" fill="#0f172a"/>'
            '<rect x="64" y="88" width="4" height="4" fill="#e2e8f0"><animate attributeName="opacity" values="0.3;1;0.3" dur="3s" repeatCount="indefinite"/></rect>'
            '<rect x="92" y="118" width="4" height="4" fill="#e2e8f0"><animate attributeName="opacity" values="1;0.2;1" dur="4s" repeatCount="indefinite"/></rect>'
            '<rect x="76" y="142" width="4" height="4" fill="#93c5fd"/>'
        )

    window = (
        '<rect x="38" y="62" width="140" height="118" fill="#3b2516"/>'
        + sky
        + '<rect x="105" y="66" width="6" height="110" fill="#3b2516"/>'
        + '<rect x="42" y="118" width="132" height="6" fill="#3b2516"/>'
        + '<rect x="32" y="176" width="152" height="8" fill="#5b3a22"/>'
    )

    # Plant below window
    plant = (
        '<g>'
        '<rect x="96" y="294" width="32" height="8" fill="#a0522d"/>'
        '<rect x="100" y="302" width="24" height="30" fill="#8b4513"/>'
        '<rect x="109" y="254" width="6" height="40" fill="#15803d"/>'
        '<rect x="91" y="264" width="18" height="10" fill="#22c55e"/>'
        '<rect x="87" y="258" width="12" height="8" fill="#4ade80"/>'
        '<rect x="115" y="256" width="20" height="10" fill="#22c55e"/>'
        '<rect x="121" y="248" width="12" height="8" fill="#4ade80"/>'
        '<rect x="99" y="244" width="20" height="10" fill="#4ade80"/>'
        '</g>'
    )

    # Framed nameplate "AYUSH PATHAK"
    name_text = (user.get("name") or USERNAME).upper()
    name_px = 3.0
    nw = pixel_text_width(name_text, name_px, 1.0)
    sign_w = max(210, nw + 36)
    sign_x = 400 - sign_w / 2
    nameplate = (
        f'<rect x="{sign_x:.1f}" y="48" width="{sign_w:.1f}" height="44" fill="#0b0e14" rx="2"/>'
        f'<rect x="{sign_x + 4:.1f}" y="52" width="{sign_w - 8:.1f}" height="36" fill="#f3eee0"/>'
        + pixel_text_path(name_text, 400 - nw / 2, 60, name_px, "#141923", 1.0)
    )

    # Scrolling commits on monitor
    commit_lines = commits + commits[:5]
    commit_svg = []
    for idx, line in enumerate(commit_lines):
        cy = 154 + idx * 18
        commit_svg.append(
            f'<text x="324" y="{cy}" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" '
            f'font-size="10.5" fill="#86efac">{html.escape(truncate(line, 29))}</text>'
        )
    monitor = (
        '<defs>'
        '<clipPath id="screen-clip"><rect x="316" y="138" width="194" height="114"/></clipPath>'
        '</defs>'
        '<rect x="308" y="130" width="210" height="142" fill="#1e2533" rx="4"/>'
        '<rect x="316" y="138" width="194" height="114" fill="#090d14"/>'
        f'<g clip-path="url(#screen-clip)"><g>{"".join(commit_svg)}'
        f'<animateTransform attributeName="transform" type="translate" '
        f'values="0,0;0,-{len(commits) * 18}" dur="18s" repeatCount="indefinite"/>'
        '</g></g>'
        '<rect x="316" y="252" width="194" height="14" fill="#0e141f"/>'
        '<text x="322" y="263" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" font-size="10" fill="#4ade80">$ git log --oneline</text>'
        '<rect x="444" y="255" width="6" height="9" fill="#4ade80"><animate attributeName="opacity" values="1;0;1" dur="1.1s" repeatCount="indefinite"/></rect>'
        '<rect x="398" y="272" width="30" height="12" fill="#374151"/>'
        '<rect x="380" y="282" width="66" height="6" fill="#4b5563"/>'
    )

    # Desk, lamp, chair, mug with animated steam
    desk = (
        '<rect x="242" y="288" width="320" height="14" fill="#704427"/>'
        '<rect x="242" y="302" width="320" height="6" fill="#52311b"/>'
        '<rect x="262" y="308" width="16" height="58" fill="#52311b"/>'
        '<rect x="526" y="308" width="16" height="58" fill="#52311b"/>'
        # Lamp
        '<rect x="252" y="278" width="24" height="10" fill="#334155"/>'
        '<rect x="261" y="218" width="6" height="60" fill="#475569"/>'
        '<polygon points="246,218 282,218 274,196 254,196" fill="#eab308"/>'
        '<polygon points="248,218 280,218 298,288 232,288" fill="#fef08a" opacity="0.06"/>'
        # Chair behind desk front
        '<rect x="384" y="276" width="56" height="44" fill="#2b3445"/>'
        '<rect x="376" y="320" width="72" height="12" fill="#1e2533"/>'
        '<rect x="408" y="332" width="8" height="32" fill="#374151"/>'
        '<rect x="388" y="364" width="48" height="6" fill="#374151"/>'
        # Mug + rising steam
        '<rect x="518" y="266" width="18" height="22" fill="#e5e7eb"/>'
        '<rect x="536" y="271" width="6" height="12" fill="#cbd5e1"/>'
        '<rect x="522" y="254" width="4" height="8" fill="#e5e7eb" opacity="0.6">'
        '<animate attributeName="y" values="258;242;258" dur="3.4s" repeatCount="indefinite"/>'
        '<animate attributeName="opacity" values="0.7;0.1;0.7" dur="3.4s" repeatCount="indefinite"/></rect>'
        '<rect x="529" y="250" width="4" height="8" fill="#e5e7eb" opacity="0.5">'
        '<animate attributeName="y" values="256;238;256" dur="4.2s" repeatCount="indefinite"/>'
        '<animate attributeName="opacity" values="0.6;0.1;0.6" dur="4.2s" repeatCount="indefinite"/></rect>'
    )

    # Analog clock on right wall
    clock = (
        '<circle cx="678" cy="76" r="26" fill="#1e2533"/>'
        '<circle cx="678" cy="76" r="21" fill="#f3eee0"/>'
        '<line x1="678" y1="76" x2="668" y2="68" stroke="#141923" stroke-width="3" stroke-linecap="square"/>'
        '<line x1="678" y1="76" x2="690" y2="64" stroke="#141923" stroke-width="2" stroke-linecap="square"/>'
        '<rect x="676" y="74" width="4" height="4" fill="#ef4444"/>'
    )

    # Two right-wall shelves: top books (top languages), bottom gold trophies
    book_colors = [
        ("#facc15", "#ca8a04", 44),  # JS
        ("#3b82f6", "#1d4ed8", 48),  # TS
        ("#22c55e", "#15803d", 42),  # Python
        ("#a855f7", "#7e22ce", 46),  # Solidity
        ("#f97316", "#c2410c", 40),  # HTML
        ("#06b6d4", "#0e7490", 44),  # CSS
    ]
    books = []
    bx = 610
    for main_c, shade_c, h in book_colors:
        by = 176 - h
        books.append(
            f'<rect x="{bx}" y="{by}" width="14" height="{h}" fill="{main_c}"/>'
            f'<rect x="{bx + 10}" y="{by}" width="4" height="{h}" fill="{shade_c}"/>'
            f'<rect x="{bx + 2}" y="{by + 6}" width="10" height="3" fill="#ffffff" opacity="0.5"/>'
        )
        bx += 17
    shelves = (
        "".join(books)
        + '<rect x="598" y="176" width="166" height="8" fill="#5c3820"/>'
        + '<rect x="598" y="250" width="166" height="8" fill="#5c3820"/>'
        # 2 crisp pixel trophies for hackathon wins
        + '<rect x="626" y="220" width="18" height="14" fill="#fbbf24"/>'
        + '<rect x="622" y="222" width="4" height="8" fill="#f59e0b"/>'
        + '<rect x="644" y="222" width="4" height="8" fill="#f59e0b"/>'
        + '<rect x="632" y="234" width="6" height="10" fill="#d97706"/>'
        + '<rect x="627" y="244" width="16" height="6" fill="#92400e"/>'
        + '<rect x="676" y="220" width="18" height="14" fill="#fbbf24"/>'
        + '<rect x="672" y="222" width="4" height="8" fill="#f59e0b"/>'
        + '<rect x="694" y="222" width="4" height="8" fill="#f59e0b"/>'
        + '<rect x="682" y="234" width="6" height="10" fill="#d97706"/>'
        + '<rect x="677" y="244" width="16" height="6" fill="#92400e"/>'
    )

    # Sleeping pixel cat + floating Zzz
    cat = (
        '<g>'
        '<rect x="614" y="348" width="52" height="16" fill="#f59e0b"/>'
        '<rect x="620" y="340" width="22" height="10" fill="#f59e0b"/>'
        '<rect x="652" y="334" width="20" height="18" fill="#fbbf24"/>'
        '<rect x="652" y="328" width="6" height="6" fill="#f59e0b"/>'
        '<rect x="666" y="328" width="6" height="6" fill="#f59e0b"/>'
        '<rect x="606" y="352" width="12" height="6" fill="#d97706"/>'
        '<rect x="656" y="342" width="4" height="2" fill="#78350f"/>'
        '<rect x="664" y="342" width="4" height="2" fill="#78350f"/>'
        '<text x="680" y="316" font-family="ui-monospace,monospace" font-weight="700" font-size="14" fill="#94a3b8">Z'
        '<animate attributeName="y" values="318;294;318" dur="3.2s" repeatCount="indefinite"/>'
        '<animate attributeName="opacity" values="0.9;0.1;0.9" dur="3.2s" repeatCount="indefinite"/></text>'
        '<text x="692" y="302" font-family="ui-monospace,monospace" font-weight="700" font-size="11" fill="#94a3b8">z'
        '<animate attributeName="y" values="304;282;304" dur="3.8s" repeatCount="indefinite"/>'
        '<animate attributeName="opacity" values="0.7;0.1;0.7" dur="3.8s" repeatCount="indefinite"/></text>'
        '</g>'
    )

    inner = stripes + floor + window + plant + nameplate + monitor + desk + clock + shelves + cat
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 408" width="800" height="408">'
        f'<defs><clipPath id="room-frame"><rect x="0" y="0" width="800" height="408" rx="14"/></clipPath></defs>'
        f'<g clip-path="url(#room-frame)">{inner}</g>'
        f'<rect x="0.5" y="0.5" width="799" height="407" rx="14" fill="none" stroke="{p["card_border"]}"/>'
        f'</svg>'
    )


def build_studio_about(user: dict, avatar_uri: str, mode: str) -> str:
    p = PALETTES[mode]
    repos = user["publicRepos"]["nodes"]
    stars = sum(r["stargazerCount"] for r in repos)
    name = html.escape(user.get("name") or USERNAME)
    loc = html.escape(user.get("location") or "Earth")
    followers = user["followers"]["totalCount"]
    pub_count = user["publicRepos"]["totalCount"]
    meta = f"{loc}  ·  {followers} followers  ·  {pub_count} repositories  ·  ★ {stars} stars"

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 210" width="800" height="210">'
        f'<rect x="0.5" y="0.5" width="799" height="209" rx="14" fill="{p["card_bg"]}" stroke="{p["card_border"]}"/>'
        + pixel_text_path("> ABOUT", 36, 30, 2.5, p["accent"], 1.2)
        + f'<text x="36" y="96" font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif" '
          f'font-size="30" font-weight="700" fill="{p["text_main"]}">{name}</text>'
        + f'<text x="36" y="132" font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif" '
          f'font-size="17" fill="{p["text_sub"]}">Full-stack &amp; AI engineer. Working on Real-Chain &amp; SpiritLabs.</text>'
        + f'<text x="36" y="178" font-family="ui-monospace,SFMono-Regular,Consolas,monospace" '
          f'font-size="15" fill="{p["text_muted"]}">{html.escape(meta)}</text>'
        + f'<rect x="646" y="42" width="118" height="118" rx="4" fill="{p["avatar_frame"]}"/>'
        + f'<rect x="650" y="46" width="110" height="110" fill="#111827"/>'
        + f'<image href="{avatar_uri}" x="650" y="46" width="110" height="110" preserveAspectRatio="xMidYMid slice" style="image-rendering:pixelated"/>'
        + "</svg>"
    )


def build_pixel_hud(user: dict, best_streak: int, mode: str) -> str:
    p = PALETTES[mode]
    commits = user["contributionsCollection"]["totalCommitContributions"]
    prs = user["pullRequests"]["totalCount"]
    stars = sum(r["stargazerCount"] for r in user["publicRepos"]["nodes"])
    metrics = [
        (f"{commits:,}", "COMMITS", 40),
        (f"{prs:,}", "PULL REQS", 230),
        (f"{stars:,}", "STARS", 440),
        (f"{best_streak}D", "BEST STREAK", 620),
    ]
    items: list[str] = []
    for val, label, x in metrics:
        items.append(pixel_text_path(val, x, 16, 3.2, p["text_main"], 1.2))
        items.append(pixel_text_path(label, x, 46, 1.8, p["text_muted"], 1.0))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 76" width="800" height="76">'
        f'<rect x="0.5" y="0.5" width="799" height="75" rx="12" fill="{p["card_bg"]}" stroke="{p["card_border"]}"/>'
        + "".join(items)
        + "</svg>"
    )


def build_pixel_header(title: str, mode: str) -> str:
    p = PALETTES[mode]
    label = f"> {title}"
    px = 2.8
    lw = pixel_text_width(label, px, 1.2)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 40" width="800" height="40">'
        + pixel_text_path(label, 0, 10, px, p["accent"], 1.2)
        + f'<line x1="{lw + 18:.1f}" y1="20" x2="800" y2="20" stroke="{p["rule"]}" stroke-width="1.5"/>'
        + "</svg>"
    )


def build_pixel_card(repo: dict | None, fallback_name: str, idx: int, mode: str) -> str:
    p = PALETTES[mode]
    name = (repo or {}).get("name") or fallback_name
    desc = (repo or {}).get("description") or "A project in progress."
    stars = (repo or {}).get("stargazerCount", 0)
    lang = ((repo or {}).get("primaryLanguage") or {}).get("name") or "TypeScript"
    badge_txt, badge_bg, badge_fg = LANG_META.get(lang, (lang[:2].upper(), "#64748b", "#ffffff"))
    tile_bg, spr_dark, spr_bright = CARD_THEMES[idx % len(CARD_THEMES)]

    lines = wrap_lines(desc, 26, 3)
    desc_svg = "".join(
        f'<text x="142" y="{54 + i * 20}" font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif" '
        f'font-size="14" fill="{p["text_muted"]}">{html.escape(line)}</text>'
        for i, line in enumerate(lines)
    )
    star_path = (
        f'<path d="M150,118 l2.5,5.1 5.6,0.8 -4.1,4 1,5.6 -5,-2.6 -5,2.6 1,-5.6 -4.1,-4 5.6,-0.8z" fill="{p["accent"]}"/>'
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 392 154" width="392" height="154">'
        f'<rect x="0.5" y="0.5" width="391" height="153" rx="12" fill="{p["card_bg"]}" stroke="{p["card_border"]}"/>'
        f'<rect x="18" y="22" width="108" height="108" rx="8" fill="{tile_bg}"/>'
        + identicon_rects(name, 30, 34, 17, spr_dark, spr_bright)
        + f'<text x="142" y="34" font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif" '
          f'font-size="17" font-weight="700" fill="{p["text_main"]}">{html.escape(truncate(name, 24))}</text>'
        + desc_svg
        + star_path
        + pixel_text_path(str(stars), 166, 118, 2.0, p["accent"], 1.0)
        + f'<rect x="268" y="114" width="24" height="22" rx="3" fill="{badge_bg}"/>'
        + f'<text x="280" y="129" text-anchor="middle" font-family="ui-monospace,Consolas,monospace" font-size="10" font-weight="700" fill="{badge_fg}">{html.escape(badge_txt)}</text>'
        + f'<text x="298" y="130" font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif" font-size="14" fill="{p["text_muted"]}">{html.escape(lang)}</text>'
        + "</svg>"
    )


def build_studio_log(user: dict, cur_streak: int, best_streak: int, mode: str) -> str:
    p = PALETTES[mode]
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"][-26:]
    total_year = cal["totalContributions"]
    cells: list[str] = []
    for wi, week in enumerate(weeks):
        for di, day in enumerate(week["contributionDays"]):
            lvl = level_index(day["contributionLevel"])
            cx = 36 + wi * 17
            cy = 72 + di * 17
            cells.append(f'<rect x="{cx}" y="{cy}" width="13" height="13" rx="2.5" fill="{p["heat"][lvl]}"/>')

    stats_svg = (
        pixel_text_path("CURRENT STREAK", 550, 72, 1.8, p["text_muted"], 1.0)
        + f'<text x="550" y="106" font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif" font-size="22" font-weight="700" fill="{p["text_main"]}">{cur_streak} days</text>'
        + pixel_text_path("BEST STREAK", 550, 128, 1.8, p["text_muted"], 1.0)
        + f'<text x="550" y="162" font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif" font-size="22" font-weight="700" fill="{p["text_main"]}">{best_streak} days</text>'
        + pixel_text_path("THIS YEAR", 550, 184, 1.8, p["text_muted"], 1.0)
        + f'<text x="550" y="216" font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif" font-size="22" font-weight="700" fill="{p["text_main"]}">{total_year:,}</text>'
    )

    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 242" width="800" height="242">'
        f'<rect x="0.5" y="0.5" width="799" height="241" rx="14" fill="{p["card_bg"]}" stroke="{p["card_border"]}"/>'
        + pixel_text_path("> ACTIVITY", 36, 30, 2.5, p["accent"], 1.2)
        + "".join(cells)
        + stats_svg
        + "</svg>"
    )


def main() -> None:
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        import subprocess
        token = subprocess.check_output(["gh", "auth", "token"], text=True).strip()

    user = fetch_github_data(token)
    avatar_uri = fetch_avatar_data_uri(user["avatarUrl"])
    weeks = user["contributionsCollection"]["contributionCalendar"]["weeks"]
    cur_streak, best_streak = compute_streaks(weeks)

    by_name = {r["name"]: r for r in user["publicRepos"]["nodes"]}
    out_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "pixel-studio")
    os.makedirs(out_dir, exist_ok=True)

    for mode in ("dark", "light"):
        files = {
            f"pixel-room-{mode}.svg": build_pixel_room(user, mode),
            f"studio-about-{mode}.svg": build_studio_about(user, avatar_uri, mode),
            f"pixel-hud-{mode}.svg": build_pixel_hud(user, best_streak, mode),
            f"pixel-header-{mode}.svg": build_pixel_header("PROJECTS", mode),
            f"studio-log-{mode}.svg": build_studio_log(user, cur_streak, best_streak, mode),
        }
        for i, repo_name in enumerate(SHOWCASE_REPOS):
            slug = repo_name.lower().replace("_", "-").strip("-")
            files[f"pixel-card-{slug}-{mode}.svg"] = build_pixel_card(by_name.get(repo_name), repo_name, i, mode)

        for fname, content in files.items():
            with open(os.path.join(out_dir, fname), "w", encoding="utf-8", newline="\n") as f:
                f.write(content)

    print(f"Generated {len(SHOWCASE_REPOS) * 2 + 10} Pixel Studio SVGs in {out_dir}")


if __name__ == "__main__":
    main()
