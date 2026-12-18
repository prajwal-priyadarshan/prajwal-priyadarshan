"""Draw this week's GitHub activity as rings: rings.py <user> <out.svg> (needs GITHUB_TOKEN)."""
import json, math, os, sys, urllib.request
from datetime import datetime, timedelta, timezone

TZ = timezone(timedelta(hours=5, minutes=30))  # IST
RINGS = [  # label, goal, unit, gradient
    ("Commits", 8, "commits", ("#e2334f", "#ef5b8e")),
    ("Pull requests", 2, "PRs", ("#a8ee45", "#dcfb63")),
    ("Repos", 3, "repos", ("#5ac8f5", "#6fe6d2")),
]
FONT = "-apple-system,BlinkMacSystemFont,'SF Pro Display','Segoe UI',Helvetica,Arial,sans-serif"


def fetch(user, days):
    parts = []
    for i, d in enumerate(days):
        a, b = d.isoformat(), (d + timedelta(days=1)).isoformat()
        parts.append(
            f'd{i}: contributionsCollection(from: "{a}", to: "{b}") {{'
            " totalCommitContributions totalPullRequestContributions"
            " totalPullRequestReviewContributions totalRepositoriesWithContributedCommits }"
        )
    query = f'{{ user(login: "{user}") {{ {" ".join(parts)} }} }}'
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}"},
    )
    data = json.load(urllib.request.urlopen(req))["data"]["user"]
    out = []
    for i in range(len(days)):
        c = data[f"d{i}"]
        out.append((
            c["totalCommitContributions"],
            c["totalPullRequestContributions"] + c["totalPullRequestReviewContributions"],
            c["totalRepositoriesWithContributedCommits"],
        ))
    return out


def grow(c, target, delay, dur=1.4):
    t = delay + dur
    return (f'<animate attributeName="stroke-dashoffset" dur="{t:.2f}s" fill="freeze" calcMode="spline" '
            f'values="{c:.1f};{c:.1f};{target:.1f}" keyTimes="0;{delay / t:.3f};1" keySplines="0 0 1 1;.2 .8 .2 1"/>')


def ring(cx, cy, r, w, pct, grad, uid, delay=0.0):
    c = 2 * math.pi * r
    rot = f'transform="rotate(-90 {cx} {cy})"'
    s = [f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{grad[0]}" stroke-opacity=".22" stroke-width="{w}"/>']
    if pct <= 0:
        return "".join(s)
    first = min(pct, 1)
    s.append(
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="url(#{uid})" stroke-width="{w}" '
        f'stroke-linecap="round" stroke-dasharray="{c:.1f} {c:.1f}" stroke-dashoffset="{c * (1 - first):.1f}" {rot}>'
        + grow(c, c * (1 - first), delay) + "</circle>"
    )
    if pct > 1:  # second lap: shadow under the end cap, then the overlap
        extra = min(pct - 1, 0.98)
        ang = 2 * math.pi * extra - math.pi / 2
        ex, ey = cx + r * math.cos(ang), cy + r * math.sin(ang)
        d = delay + 1.1
        s.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="{w / 2:.1f}" fill="#000" filter="url(#sh)" opacity=".6">'
                 f'<animate attributeName="opacity" dur="{d + .4:.2f}s" values="0;0;.6" keyTimes="0;{d / (d + .4):.3f};1" fill="freeze"/></circle>')
        s.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="{grad[1]}" stroke-width="{w}" '
            f'stroke-linecap="round" stroke-dasharray="{c:.1f} {c:.1f}" stroke-dashoffset="{c * (1 - extra):.1f}" {rot}>'
            + grow(c, c * (1 - extra), d, 0.9) + "</circle>"
        )
    return "".join(s)


def rings(cx, cy, radii, w, values, tag, delay=0.0):
    return "".join(
        ring(cx, cy, r, w, v / g, grad, f"g{k}", delay + 0.15 * k)
        for k, (r, v, (_, g, _, grad)) in enumerate(zip(radii, values, RINGS))
    )


def svg(week, today_idx, today):
    W, H = 880, 660
    vals = week[today_idx]
    met = sum(v >= g for v, (_, g, _, _) in zip(vals, RINGS))
    o = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
        "<style>",
        f"text{{font-family:{FONT}}}",
        "</style><defs>",
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#111"/><stop offset="1" stop-color="#000"/></linearGradient>',
        '<filter id="sh" x="-100%" y="-100%" width="300%" height="300%"><feGaussianBlur stdDeviation="5"/></filter>',
    ]
    for k, (*_, (a, b)) in enumerate(RINGS):
        o.append(f'<linearGradient id="g{k}" x1="1" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{a}"/><stop offset="1" stop-color="{b}"/></linearGradient>')
    o.append("</defs>")
    o.append(f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="28" fill="url(#bg)" stroke="#1e1e1e" stroke-width="2"/>')
    o.append(f'<text x="56" y="80" fill="#fff" font-size="30">{today:%A}</text>')
    o.append(f'<text x="{W - 56}" y="80" fill="#8a8a8a" font-size="22" text-anchor="end">{met} of 3 goals met</text>')

    o.append(rings(240, 300, (166, 120, 74), 40, vals, "big"))

    for k, ((label, goal, unit, (a, _)), v) in enumerate(zip(RINGS, vals)):
        y = 196 + k * 104
        o.append(f'<rect x="480" y="{y - 15}" width="16" height="16" rx="4" fill="{a}"/>')
        o.append(f'<text x="508" y="{y}" fill="#9a9a9a" font-size="22">{label}</text>')
        o.append(f'<text x="{W - 56}" y="{y}" fill="#8a8a8a" font-size="22" text-anchor="end">{round(100 * v / goal)}%</text>')
        o.append(f'<text x="480" y="{y + 48}" fill="#fff" font-size="40" font-weight="500">{v:,}'
                 f'<tspan fill="#8a8a8a" font-size="22" font-weight="400"> / {goal} {unit}</tspan></text>')

    for i, (d, vals_i) in enumerate(zip("MTWTFSS", week)):
        x = 140 + i * 100
        if i == today_idx:
            o.append(f'<rect x="{x - 46}" y="510" width="92" height="132" rx="16" fill="#1a1a1a"/>')
        o.append(rings(x, 556, (30, 22, 14), 6, vals_i, "mini", 0.4) if i <= today_idx
                 else "".join(f'<circle cx="{x}" cy="556" r="{r}" fill="none" stroke="{c}" stroke-opacity=".22" stroke-width="6"/>'
                              for r, (*_, (c, _)) in zip((30, 22, 14), RINGS)))
        col = "#fff" if i == today_idx else "#8a8a8a"
        o.append(f'<text x="{x}" y="624" fill="{col}" font-size="22" text-anchor="middle">{d}</text>')
    o.append("</svg>")
    return "\n".join(o)


def main():
    user, out = sys.argv[1], sys.argv[2]
    now = datetime.now(TZ)
    today = now.replace(hour=0, minute=0, second=0, microsecond=0)
    monday = today - timedelta(days=today.weekday())
    days = [monday + timedelta(days=i) for i in range(today.weekday() + 1)]
    week = fetch(user, days) + [(0, 0, 0)] * (6 - today.weekday())
    with open(out, "w") as f:
        f.write(svg(week, today.weekday(), today))


if __name__ == "__main__":
    main()
