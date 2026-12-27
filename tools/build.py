"""Build the profile README graphics into assets/ (dark and light versions).

    python tools/build.py

Every number and claim comes from the project's own README, as already
checked for the portfolio (https://ara-5.github.io/Portfolio/). Edit the
CONTENT section, then re-run. Fonts (Space Grotesk, Inter; SIL OFL 1.1) are
subset to the characters used and embedded, because GitHub shows README
images without loading outside fonts.
"""
import base64
import io
import math
import pathlib
import re
from html import escape

from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC, OUT = ROOT / "src", ROOT / "assets"

THEMES = {
    "dark": dict(panel="#060F21", card="#0A1629", card2="#0F1D36", line="#1B2B47", grid="#00D4FF",
                 grid_op=0.07, text="#F0F4FF", muted="#93A3C0", accent="#00D4FF", accent_text="#00D4FF",
                 coral="#FF4D6D", amber="#FBBF24", green="#34D399", violet="#8B9CFF", glow=0.20, shadow=0.0),
    "light": dict(panel="#FFFFFF", card="#FFFFFF", card2="#F3F6FA", line="#D8E0EB", grid="#0369A1",
                  grid_op=0.06, text="#0B1324", muted="#4B5A73", accent="#0284C7", accent_text="#0369A1",
                  coral="#E11D48", amber="#B45309", green="#047857", violet="#4F46E5", glow=0.10, shadow=0.0),
}

# ── CONTENT ───────────────────────────────────────────────────────────────
HERO = dict(
    kicker="AI ENGINEER · SHARJAH, UAE",
    first="Athira", last="Anil Kumar",
    role="Agentic AI · LLM security · AI governance",
    status="Open to AI Engineer, GenAI and AI Security roles",
    stats=[("13", "case studies", "on the portfolio"), ("IEEE", "published", "research, 2025")],
)

ARAVEX = dict(
    kicker="FLAGSHIP · AI AGENT SECURITY", title="Aravex", tagline="Attack. Defend. Verify.",
    desc="A red-team engine attacks an agent system across 11 attack categories, a zero-trust gateway rules on "
         "every tool call, and each attack is replayed to prove the fix holds. Includes an MCP proxy.",
    stats=[("19 → 6", "successful attacks, bare agent", "vs. behind the gateway"),
           ("0", "left in any category", "a gateway can address"),
           ("5 / 5", "harmless actions still", "allowed after the new rule")],
    shot="aravex.webp", bar="agentshield · security scorecard",
)

HALVES = [
    dict(name="gateway", kicker="LLM SECURITY · LIVE DEMO", title="AI Security Gateway",
         desc="Middleware between users and LLMs: catches prompt injection, jailbreaks, PII and malicious "
              "tool calls, then allows, sanitizes or blocks, with a full audit log.",
         big="96.9%", label="recall on held-out attacks, 0% false positives",
         shot="ai-security-gateway.webp", bar="evaluation · headline numbers"),
    dict(name="grc", kicker="AI GOVERNANCE, RISK & COMPLIANCE", title="AI GRC Toolkit",
         desc="Describe a company and its AI systems; get EU, US, UK, India and UAE rule checks, risk "
              "registers, audit reports and board memos in Word and Excel.",
         big="33 → 0", label="of 50 planted instructions still working, after fixes",
         shot="ai-grc-toolkit.webp", bar="AI risk dashboard"),
]

CHAMPIONSHIP = dict(
    kicker="DUBAI AI AGENTS CHAMPIONSHIP · 3 ENTRIES",
    title="Three agents that ask before they act",
    entries=[
        dict(name="AraSure", tag="Banking", shot="banking-agent.webp",
             desc="Pre-screens UAE personal loans from a payslip and bank statement, catches tampered "
                  "statements, and leaves every decision to a person."),
        dict(name="FairClaim", tag="Consumer rights", shot="fairclaim.webp",
             desc="Owns a refund dispute until the money is in the bank. 0 of 40 hostile seller "
                  "messages got through its four defence layers."),
        dict(name="IndependenceOS", tag="Accessibility", shot="independenceos.webp",
             desc="Fills in web forms screen readers cannot use, for blind and low-vision people, and "
                  "asks before anything is submitted."),
    ],
)

STACK = [
    ("AGENTS & LLMS", ["LangGraph", "LangChain", "Claude API", "Ollama", "MCP", "RAGAs", "FAISS", "BM25",
                       "Cross-encoder reranking", "LLM-as-judge", "Azure OpenAI"]),
    ("AI SECURITY", ["Prompt injection testing", "AI red teaming", "OWASP LLM Top 10", "Zero-trust gateways",
                     "OPA / Rego", "MCP security"]),
    ("GOVERNANCE", ["EU AI Act", "NIST AI RMF", "ISO/IEC 42001", "NIST SP 800-53", "SOC 2 mapping"]),
    ("ML & RL", ["Transformers", "DistilBERT", "SHAP", "PPO", "Stable Baselines3", "PettingZoo", "Contextual bandits"]),
]
# Build tools shown as logos (skill-icons by tandpfun, MIT: src/icons/LICENSE). (label, icon file stem)
ICONS = [("Python", "Python"), ("TypeScript", "TypeScript"), ("FastAPI", "FastAPI"), ("Next.js", "NextJS"),
         ("NestJS", "NestJS"), ("PostgreSQL", "PostgreSQL"), ("Prisma", "Prisma"), ("Docker", "Docker"),
         ("GitHub Actions", "GithubActions"), ("Azure", "Azure"), ("Prometheus", "Prometheus"), ("Grafana", "Grafana")]

# ── fonts: subset, embed, measure ──────────────────────────────────────────
FONTS = {"SG": SRC / "fonts" / "space-grotesk-latin.woff2", "IN": SRC / "fonts" / "inter-latin.woff2"}


def all_text():
    parts = [str(v) for v in HERO.values() if isinstance(v, str)]
    parts += [x for s in HERO["stats"] for x in s]
    for d in [ARAVEX, *HALVES]:
        parts += [str(v) for v in d.values() if isinstance(v, str)]
    parts += [x for s in ARAVEX["stats"] for x in s]
    parts += [CHAMPIONSHIP["kicker"], CHAMPIONSHIP["title"]]
    for e in CHAMPIONSHIP["entries"]:
        parts += list(e.values())
    for label, items in STACK:
        parts += [label, *items]
    parts += ["BUILD WITH"] + [label for label, _ in ICONS]
    parts.append("GATEWAY identity · policy · approval illustration · simulated traffic 0123456789")
    return "".join(parts)


CHARS = "".join(sorted(set(all_text()) | set(" .,·→/%&-")))
_embed, _measure = {}, {}


def font_css():
    if not _embed:
        for key, path in FONTS.items():
            f = TTFont(path)
            opts = Options(); opts.flavor = "woff2"; opts.layout_features = ["*"]
            sub = Subsetter(opts); sub.populate(text=CHARS); sub.subset(f)
            buf = io.BytesIO(); f.flavor = "woff2"; f.save(buf)
            _embed[key] = base64.b64encode(buf.getvalue()).decode()
    return "".join(
        f"@font-face{{font-family:'{k}';font-weight:300 700;src:url(data:font/woff2;base64,{v}) format('woff2');}}"
        for k, v in _embed.items())


def width(text, family, size, weight):
    key = (family, weight)
    if key not in _measure:
        f = TTFont(FONTS[family])
        inst = instancer.instantiateVariableFont(f, {"wght": weight})
        _measure[key] = (inst.getBestCmap(), inst["hmtx"].metrics, inst["head"].unitsPerEm)
    cmap, hmtx, upm = _measure[key]
    # A character missing from the font (e.g. →) is drawn by a fallback font: assume a full em.
    return sum(hmtx[cmap[ord(c)]][0] if ord(c) in cmap else upm for c in text) * size / upm


def wrap(text, family, size, weight, max_w):
    lines, cur = [], ""
    for word in text.split():
        test = f"{cur} {word}".strip()
        if width(test, family, size, weight) <= max_w:
            cur = test
        else:
            lines.append(cur); cur = word
    return lines + [cur] if cur else lines


# ── svg helpers ────────────────────────────────────────────────────────────
def T(x, y, s, family, size, weight, fill, anchor="start", spacing=0, extra=""):
    ls = f' letter-spacing="{spacing}"' if spacing else ""
    fam = {"SG": "SG, 'Space Grotesk', sans-serif", "IN": "IN, Inter, sans-serif",
           "MONO": "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"}[family]
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{fam}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}"{ls}{extra}>{escape(s)}</text>')


def lines(x, y, rows, family, size, weight, fill, lh):
    return "".join(T(x, y + i * lh, r, family, size, weight, fill) for i, r in enumerate(rows))


def shot_uri(name, w, h, top=0.0):
    """Cover-crop a screenshot to w×h (anchored near the top) and return a webp data URI."""
    im = Image.open(SRC / "shots" / name).convert("RGB")
    scale = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
    left = (im.width - w) // 2
    y0 = round((im.height - h) * top)
    im = im.crop((left, y0, left + w, y0 + h))
    buf = io.BytesIO(); im.save(buf, "WEBP", quality=82, method=6)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def window(uid, x, y, w, h, img, bar, c, r=18):
    """A screenshot in a rounded window frame with a title bar."""
    bh = 44
    return f"""
  <clipPath id="clip-{uid}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}"/></clipPath>
  <g clip-path="url(#clip-{uid})">
    <rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c['card2']}"/>
    <image href="{img}" x="{x}" y="{y + bh}" width="{w}" height="{h - bh}" preserveAspectRatio="xMidYMin slice"/>
    <rect x="{x}" y="{y}" width="{w}" height="{bh}" fill="{c['card2']}"/>
    <circle cx="{x + 24}" cy="{y + bh / 2}" r="6" fill="{c['muted']}" opacity="0.35"/>
    <circle cx="{x + 44}" cy="{y + bh / 2}" r="6" fill="{c['muted']}" opacity="0.35"/>
    <circle cx="{x + 64}" cy="{y + bh / 2}" r="6" fill="{c['muted']}" opacity="0.35"/>
    {T(x + 90, y + bh / 2 + 7, bar, "MONO", 18, 400, c['muted'])}
  </g>
  <rect x="{x + 0.5}" y="{y + 0.5}" width="{w - 1}" height="{h - 1}" rx="{r}" fill="none" stroke="{c['line']}"/>"""


def svg(w, h, body, c, title, extra_css=""):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img">
<title>{escape(title)}</title>
<style>{font_css()}{extra_css}</style>
<defs>
  <linearGradient id="brand" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c['accent']}"/><stop offset="1" stop-color="{c['violet']}"/></linearGradient>
  <linearGradient id="edge" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{c['accent']}" stop-opacity="0"/><stop offset="0.5" stop-color="{c['accent']}" stop-opacity="0.9"/><stop offset="1" stop-color="{c['violet']}" stop-opacity="0"/></linearGradient>
  <radialGradient id="glow" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{c['accent']}" stop-opacity="{c['glow']}"/><stop offset="1" stop-color="{c['accent']}" stop-opacity="0"/></radialGradient>
  <pattern id="grid" width="44" height="44" patternUnits="userSpaceOnUse"><path d="M44 0H0V44" fill="none" stroke="{c['grid']}" stroke-opacity="{c['grid_op']}"/></pattern>
</defs>
{body}
</svg>
"""


def card_frame(w, h, c, r=32):
    return (f'<rect x="1" y="1" width="{w - 2}" height="{h - 2}" rx="{r}" fill="{c["card"]}" stroke="{c["line"]}" stroke-width="2"/>'
            f'<rect x="{r}" y="1" width="{w - 2 * r}" height="2" fill="url(#edge)"/>')


# ── hero ───────────────────────────────────────────────────────────────────
def hero(c):
    W, H = 1760, 680
    h = HERO
    b = [f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="36" fill="{c["panel"]}" stroke="{c["line"]}" stroke-width="2"/>',
         f'<clipPath id="hclip"><rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="36"/></clipPath>',
         f'<g clip-path="url(#hclip)"><rect width="{W}" height="{H}" fill="url(#grid)"/>'
         f'<ellipse cx="1350" cy="330" rx="520" ry="360" fill="url(#glow)"/></g>',
         f'<rect x="36" y="1" width="{W - 72}" height="2" fill="url(#edge)"/>']
    x = 84
    b.append(f'<rect x="{x}" y="112" width="40" height="2" fill="{c["accent"]}"/>')
    b.append(T(x + 56, 120, h["kicker"], "SG", 22, 600, c["accent_text"], spacing=4))
    b.append(T(x - 4, 240, h["first"], "SG", 118, 700, c["text"], spacing=-2))
    b.append(T(x - 4, 356, h["last"], "SG", 118, 700, "url(#brand)", spacing=-2))
    b.append(T(x, 424, h["role"], "IN", 32, 400, c["muted"]))
    pw = width(h["status"], "IN", 24, 500) + 84
    b.append(f'<rect x="{x}" y="462" width="{pw:.0f}" height="56" rx="28" fill="{c["green"]}" fill-opacity="0.10" stroke="{c["green"]}" stroke-opacity="0.45"/>')
    b.append(f'<circle class="pulse" cx="{x + 32}" cy="490" r="7" fill="{c["green"]}">'
             '<animate attributeName="r" values="7;20;20" keyTimes="0;0.7;1" dur="2.4s" repeatCount="indefinite"/>'
             '<animate attributeName="opacity" values="0.6;0;0" keyTimes="0;0.7;1" dur="2.4s" repeatCount="indefinite"/></circle>')
    b.append(f'<circle cx="{x + 32}" cy="490" r="7" fill="{c["green"]}"/>')
    b.append(T(x + 54, 498, h["status"], "IN", 24, 500, c["text"]))
    sx = x
    for big, l1, l2 in h["stats"]:
        b.append(T(sx, 600, big, "SG", 46, 700, c["text"]))
        bw = width(big, "SG", 46, 700)
        b.append(T(sx + bw + 14, 584, l1, "IN", 22, 400, c["muted"]))
        b.append(T(sx + bw + 14, 613, l2, "IN", 22, 400, c["muted"]))
        sx += bw + 14 + max(width(l1, "IN", 22, 400), width(l2, "IN", 22, 400)) + 52

    # gateway illustration
    gx, gy = 1350, 318
    src = ["user prompt", "web page", "email", "MCP server"]
    dst = ["crm.write", "email.send", "db.query", "files.read"]
    ys = [150, 262, 374, 486]
    sxp, txp = 1012, 1690

    def curve(x1, y1, x2, y2):
        m = (x1 + x2) / 2
        return f"M{x1} {y1} C{m} {y1} {m} {y2} {x2} {y2}"

    for i, (s_, t_) in enumerate(zip(src, dst)):
        b.append(f'<path d="{curve(sxp, ys[i], gx, gy)}" fill="none" stroke="{c["accent"]}" stroke-opacity="0.22" stroke-width="2"/>')
        b.append(f'<path d="{curve(gx, gy, txp, ys[i])}" fill="none" stroke="{c["accent"]}" stroke-opacity="0.22" stroke-width="2"/>')
        b.append(f'<circle cx="{sxp}" cy="{ys[i]}" r="6" fill="{c["muted"]}"/>')
        b.append(f'<circle cx="{txp}" cy="{ys[i]}" r="6" fill="{c["accent"]}"/>')
        b.append(T(sxp - 6, ys[i] - 18, s_, "MONO", 19, 400, c["muted"]))
        b.append(T(txp + 6, ys[i] - 18, t_, "MONO", 19, 400, c["muted"], anchor="end"))
    hexp = " ".join(f"{gx + 62 * math.cos(math.radians(60 * k - 90)):.1f},{gy + 62 * math.sin(math.radians(60 * k - 90)):.1f}"
                    for k in range(6))
    b.append(f'<circle cx="{gx}" cy="{gy}" r="96" fill="{c["accent"]}" fill-opacity="0.06" stroke="{c["accent"]}" stroke-opacity="0.18"/>')
    b.append(f'<polygon points="{hexp}" fill="{c["card2"]}" stroke="{c["accent"]}" stroke-width="3"/>')
    b.append(f'<path d="M{gx} {gy - 26} l20 8 v14 c0 14 -9 22 -20 28 c-11 -6 -20 -14 -20 -28 v-14 z" fill="none" stroke="{c["accent"]}" stroke-width="3" stroke-linejoin="round"/>')
    b.append(f'<path d="M{gx - 8} {gy} l6 6 l11 -12" fill="none" stroke="{c["accent"]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>')
    b.append(T(gx, gy + 112, "GATEWAY", "SG", 22, 700, c["text"], anchor="middle", spacing=3))
    b.append(T(gx, gy + 140, "identity · policy · approval", "MONO", 18, 400, c["muted"], anchor="middle"))
    # packets: (source, tool, kind, begin)
    D = 6.0
    packets = [(0, 1, "pass", 0.0), (2, 2, "deny", 1.0), (1, 0, "pass", 2.0), (3, 3, "hold", 3.0),
               (2, 1, "pass", 4.0), (0, 0, "deny", 5.0)]
    for k, (si, ti, kind, begin) in enumerate(packets):
        full = curve(sxp, ys[si], gx, gy) + " " + curve(gx, gy, txp, ys[ti])[1:].replace(f"{gx} {gy} C", "C", 1)
        half = curve(sxp, ys[si], gx, gy)
        col = {"pass": c["accent"], "deny": c["coral"], "hold": c["amber"]}[kind]
        anim = f'dur="{D}s" begin="{begin}s" repeatCount="indefinite"'
        if kind == "pass":
            motion = f'<animateMotion {anim} path="{full}" keyPoints="0;1;1" keyTimes="0;0.55;1" calcMode="linear"/>'
            op = f'<animate attributeName="opacity" {anim} values="0;1;1;0;0" keyTimes="0;0.04;0.5;0.56;1"/>'
        elif kind == "hold":
            motion = f'<animateMotion {anim} path="{full}" keyPoints="0;0.5;0.5;1;1" keyTimes="0;0.28;0.5;0.78;1" calcMode="linear"/>'
            op = (f'<animate attributeName="opacity" {anim} values="0;1;1;0.3;1;0.3;1;1;0;0" keyTimes="0;0.04;0.28;0.33;0.38;0.43;0.48;0.74;0.8;1"/>'
                  f'<animate attributeName="fill" {anim} values="{c["amber"]};{c["amber"]};{c["accent"]};{c["accent"]}" keyTimes="0;0.5;0.52;1"/>')
        else:
            motion = f'<animateMotion {anim} path="{half}" keyPoints="0;1;1" keyTimes="0;0.3;1" calcMode="linear"/>'
            op = f'<animate attributeName="opacity" {anim} values="0;1;1;0;0" keyTimes="0;0.04;0.29;0.32;1"/>'
            b.append(f'<circle class="pkt" cx="{gx}" cy="{gy}" r="70" fill="none" stroke="{c["coral"]}" stroke-width="3" opacity="0">'
                     f'<animate attributeName="r" {anim} values="66;66;110;110" keyTimes="0;0.3;0.48;1"/>'
                     f'<animate attributeName="opacity" {anim} values="0;0;0.9;0;0" keyTimes="0;0.29;0.31;0.48;1"/></circle>')
        b.append(f'<circle class="pkt" r="8" fill="{col}" opacity="0">{motion}{op}</circle>')
    b.append(T(W - 70, H - 46, "illustration · simulated traffic", "MONO", 17, 400, c["muted"], anchor="end"))
    css = "@media (prefers-reduced-motion: reduce){.pkt,.pulse{display:none}}"
    title = "Athira Anil Kumar, AI Engineer in Sharjah, UAE: agentic AI, LLM security, AI governance"
    return svg(W, H, "\n".join(b), c, title, css)


# ── cards ──────────────────────────────────────────────────────────────────
def aravex_card(c):
    W, H = 1760, 720
    a = ARAVEX
    b = [card_frame(W, H, c)]
    x, tw = 64, 760
    b.append(T(x, 104, a["kicker"], "SG", 22, 600, c["accent_text"], spacing=4))
    b.append(T(x - 3, 196, a["title"], "SG", 92, 700, c["text"], spacing=-1.5))
    b.append(T(x, 252, a["tagline"], "SG", 40, 600, "url(#brand)"))
    d = wrap(a["desc"], "IN", 27, 400, tw)
    b.append(lines(x, 316, d, "IN", 27, 400, c["muted"], 41))
    sy = 316 + len(d) * 41 + 54
    colw = tw / 3
    for i, (big, l1, l2) in enumerate(a["stats"]):
        sx = x + i * colw
        b.append(f'<rect x="{sx}" y="{sy - 2}" width="{colw - 32:.0f}" height="2" fill="{c["line"]}"/>')
        b.append(T(sx, sy + 58, big, "SG", 50, 700, c["accent"] if i == 0 else c["text"]))
        b.append(lines(sx, sy + 96, wrap(f"{l1} {l2}", "IN", 20, 400, colw - 40), "IN", 20, 400, c["muted"], 27))
    b.append(window("ax", 880, 56, 816, H - 112, shot_uri(a["shot"], 816, H - 112 - 44, 0.0), a["bar"], c))
    return svg(W, H, "\n".join(b), c, "Aravex: attack, defend, verify. 19 to 6 successful attacks behind the gateway.")


def half_card(c, d):
    W, H = 860, 800
    b = [card_frame(W, H, c)]
    b.append(window(d["name"], 28, 28, W - 56, 380, shot_uri(d["shot"], W - 56, 380 - 44, 0.0), d["bar"], c))
    x, tw = 52, W - 104
    b.append(T(x, 470, d["kicker"], "SG", 20, 600, c["accent_text"], spacing=3.5))
    b.append(T(x - 2, 528, d["title"], "SG", 48, 700, c["text"], spacing=-0.5))
    dl = wrap(d["desc"], "IN", 25, 400, tw)
    b.append(lines(x, 576, dl, "IN", 25, 400, c["muted"], 37))
    b.append(f'<rect x="{x}" y="{H - 104}" width="{tw}" height="2" fill="{c["line"]}"/>')
    bw = width(d["big"], "SG", 44, 700)
    b.append(T(x, H - 46, d["big"], "SG", 44, 700, c["accent"]))
    ll = wrap(d["label"], "IN", 21, 400, tw - bw - 24)
    b.append(lines(x + bw + 22, H - 46 - (len(ll) - 1) * 28 / 2 - (0 if len(ll) > 1 else 6), ll, "IN", 21, 400, c["muted"], 28))
    return svg(W, H, "\n".join(b), c, f"{d['title']}: {d['big']} {d['label']}")


def championship_card(c):
    W, H = 1760, 800
    ch = CHAMPIONSHIP
    b = [card_frame(W, H, c)]
    b.append(T(64, 100, ch["kicker"], "SG", 22, 600, c["accent_text"], spacing=4))
    b.append(T(62, 164, ch["title"], "SG", 56, 700, c["text"], spacing=-0.5))
    pw, gap = (W - 128 - 2 * 32) / 3, 32
    for i, e in enumerate(ch["entries"]):
        px = 64 + i * (pw + gap)
        b.append(window(f"c{i}", px, 212, pw, 300, shot_uri(e["shot"], round(pw), 300 - 44, 0.0), e["tag"].lower(), c, r=16))
        b.append(T(px, 572, e["name"], "SG", 38, 700, c["text"]))
        tagx = px + width(e["name"], "SG", 38, 700) + 18
        tw_ = width(e["tag"].upper(), "SG", 15, 600) + 3 * len(e["tag"]) + 28
        b.append(f'<rect x="{tagx:.0f}" y="546" width="{tw_:.0f}" height="34" rx="17" fill="{c["accent"]}" fill-opacity="0.10" stroke="{c["accent"]}" stroke-opacity="0.4"/>')
        b.append(T(tagx + 14, 569, e["tag"].upper(), "SG", 15, 600, c["accent_text"], spacing=2.5))
        b.append(lines(px, 618, wrap(e["desc"], "IN", 23, 400, pw - 8), "IN", 23, 400, c["muted"], 34))
    return svg(W, H, "\n".join(b), c, "Dubai AI Agents Championship: AraSure, FairClaim and IndependenceOS")


def icon(stem, theme, x, y, size):
    """Inline one skill-icons logo as a nested <svg>, with its ids prefixed so they cannot collide."""
    variant = SRC / "icons" / f"{stem}-{'Dark' if theme == 'dark' else 'Light'}.svg"
    src = (variant if variant.exists() else SRC / "icons" / f"{stem}.svg").read_text(encoding="utf-8")
    inner = src[src.index(">", src.index("<svg")) + 1: src.rindex("</svg>")]
    for old in set(re.findall(r'id="([^"]+)"', inner)):
        new = f"{stem}-{theme}-{old}"
        inner = inner.replace(f'id="{old}"', f'id="{new}"').replace(f"url(#{old})", f"url(#{new})").replace(f'href="#{old}"', f'href="#{new}"')
    return f'<svg x="{x:.1f}" y="{y}" width="{size}" height="{size}" viewBox="0 0 256 256">{inner}</svg>'


def stack_card(c, theme):
    W = 1760
    x0, cx, maxx, ch, gapx, gapy, fs = 64, 400, W - 64, 60, 14, 14, 27
    rows, y = [], 64
    # logo row for the build tools
    rows.append(T(x0, y + 26, "BUILD WITH", "SG", 23, 600, c["accent_text"], spacing=3.5))
    y += 60
    cell, size = (W - 2 * x0) / len(ICONS), 92
    for i, (label, stem) in enumerate(ICONS):
        mid = x0 + cell * i + cell / 2
        rows.append(icon(stem, theme, mid - size / 2, y, size))
        lab = wrap(label, "IN", 19, 500, cell - 12)
        rows.append("".join(T(mid, y + size + 34 + k * 24, s, "IN", 19, 500, c["muted"], anchor="middle") for k, s in enumerate(lab)))
    y += size + 34 + 24 + 36
    rows.append(f'<rect x="{x0}" y="{y}" width="{W - 2 * x0}" height="2" fill="{c["line"]}"/>')
    y += 40
    for label, items in STACK:
        rows.append(T(x0, y + 39, label, "SG", 23, 600, c["accent_text"], spacing=3.5))
        x = cx
        for it in items:
            w = width(it, "IN", fs, 500) + 44
            if x + w > maxx:
                x, y = cx, y + ch + gapy
            rows.append(f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="{ch}" rx="{ch / 2}" fill="{c["card2"]}" stroke="{c["line"]}"/>')
            rows.append(T(x + 22, y + 40, it, "IN", fs, 500, c["text"]))
            x += w + gapx
        y += ch + 34
    H = y + 30
    body = card_frame(W, H, c) + "\n" + "\n".join(rows)
    return svg(W, H, body, c, "Stack. Build with: " + ", ".join(l for l, _ in ICONS) + ". "
               + "; ".join(f"{l.title()}: {', '.join(i)}" for l, i in STACK))


def main():
    OUT.mkdir(exist_ok=True)
    for theme, c in THEMES.items():
        files = {"hero": hero(c), "aravex": aravex_card(c), "championship": championship_card(c), "stack": stack_card(c, theme)}
        for d in HALVES:
            files[d["name"]] = half_card(c, d)
        for name, content in files.items():
            p = OUT / f"{name}-{theme}.svg"
            p.write_text(content, encoding="utf-8", newline="\n")
            print(f"{p.name:28s} {p.stat().st_size / 1024:6.1f} KB")


if __name__ == "__main__":
    main()
