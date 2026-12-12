"""One-screen management dashboard, drawn with HTML/CSS so it looks the same on every screen."""
from html import escape

import numpy as np
import streamlit as st

# light-dark(a, b): first colour in light mode, second in dark mode. Streamlit sets the mode on
# the page itself, so the dashboard follows the menu switch at once.
CSS = """<style>
.dss{font-family:"Source Sans Pro","Source Sans 3",Arial,sans-serif;color:light-dark(#16233b,#e6edf7);display:flex;flex-direction:column;gap:16px}
.dss *{box-sizing:border-box;margin:0;padding:0}
.dss .hero{background:linear-gradient(120deg,#14213d,#1f4e8c);color:#fff;border-radius:16px;padding:24px 28px;
  display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:16px}
.dss .hero small{display:block;font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:#b9d2f3}
.dss .hero b{display:block;font-size:36px;line-height:1.2}
.dss .hero .why{font-size:15px;color:#dbe8fb;max-width:620px}
.dss .scores{display:flex;gap:12px;flex-wrap:wrap}
.dss .score{background:rgba(255,255,255,.12);border-radius:12px;padding:12px 20px;text-align:center;min-width:130px}
.dss .score b{font-size:28px}
.dss .tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:16px}
.dss .card{background:light-dark(#fff,#1a1f2b);border:1px solid light-dark(#e3e8f0,#2d3546);border-radius:14px;padding:18px 20px;box-shadow:0 2px 8px rgba(20,33,61,.06)}
.dss .tile small{display:block;color:light-dark(#64748b,#9aa8bd);font-size:14px}
.dss .tile b{display:block;font-size:28px;line-height:1.35}
.dss .tile span{color:light-dark(#64748b,#9aa8bd);font-size:13px}
.dss h4{font-size:17px;font-weight:700;margin-bottom:12px;color:light-dark(#16233b,#e6edf7);padding:0}
.dss .scroll{overflow-x:auto}
.dss table{width:100%;border-collapse:collapse;font-size:15px;margin:0}
.dss th{color:light-dark(#64748b,#9aa8bd);font-size:13px;font-weight:600;text-align:left;padding:6px 10px;border:0;border-bottom:1px solid light-dark(#e3e8f0,#2d3546);background:none}
.dss td{padding:9px 10px;border:0;border-bottom:1px solid light-dark(#eef1f6,#262d3b);vertical-align:middle}
.dss tr.win td{background:light-dark(#eef5fe,#1c3252);font-weight:700}
.dss .rank{display:inline-flex;width:28px;height:28px;border-radius:50%;background:light-dark(#eef1f6,#2d3546);align-items:center;justify-content:center;font-weight:700;font-size:14px}
.dss tr.win .rank{background:#2a78d6;color:#fff}
.dss .barcell{display:flex;align-items:center;gap:10px;min-width:150px}
.dss .track{flex:1;height:10px;background:light-dark(#eef1f6,#2d3546);border-radius:6px;overflow:hidden}
.dss .fill{height:100%;background:#2a78d6;border-radius:6px}
.dss .val{min-width:48px;text-align:right;font-variant-numeric:tabular-nums}
.dss .two{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:16px}
.dss .wrow{display:grid;grid-template-columns:minmax(90px,150px) 1fr 52px;gap:10px;align-items:center;margin-bottom:12px;font-size:14px}
.dss table.heat{border-collapse:separate;border-spacing:3px}
.dss .heat th{text-align:center;border:0}
.dss .heat th:first-child{text-align:left}
.dss .heat td{text-align:center;border:0;border-radius:8px;padding:10px 8px;white-space:nowrap}
.dss .heat td.name{text-align:left;background:none;font-weight:600}
.dss .chip{display:inline-block;border-radius:20px;padding:5px 12px;margin:0 8px 8px 0;font-size:14px}
.dss .good{background:light-dark(#e6f6ee,#123527);color:light-dark(#0b6b41,#7fe0b0)}
.dss .bad{background:light-dark(#fdf0e3,#3a2a17);color:light-dark(#8a4b0f,#f5c58a)}
</style>"""


def _shade(x):
    """Light-to-dark blue for x in [0, 1]; returns background and text colour."""
    low, high = np.array([238, 245, 254]), np.array([20, 75, 145])
    r, g, b = (low + (high - low) * x).astype(int)
    return f"rgb({r},{g},{b})", "#fff" if x > 0.55 else "#16233b"


def build_html(res):
    names = [escape(x) for x in res["names"]]
    crit = [escape(x) for x in res["criteria"]]
    units = [escape(x) for x in res["units"]]
    benefit = np.array(res["benefit"], bool)
    data, methods = res["data"], res["methods"]
    results = {"AHP": res["ahp"], "TOPSIS": res["topsis"]}
    lead = methods[0]
    scores = results[lead]["scores"]
    order = np.argsort(results[lead]["rank"], kind="stable")
    best, second = int(order[0]), int(order[1])
    w = res["ahp"]["weights"]
    winners = {m: " / ".join(names[i] for i in np.where(results[m]["rank"] == 1)[0]) for m in methods}
    agree = len(set(winners.values())) == 1

    strong, weak = [], []
    for j, c in enumerate(crit):
        col = data[:, j]
        top, bottom = (col.max(), col.min()) if benefit[j] else (col.min(), col.max())
        label = f"{c}: {col[best]:g} {units[j]}"
        if col[best] == top:
            strong.append(label)
        elif col[best] == bottom:
            weak.append(label)

    main = int(np.argmax(w))
    why = f"Most important criterion: {crit[main]} (weight {w[main]:.3f}). "
    why += f"{names[best]} is the best of all on {len(strong)} of {len(crit)} criteria."
    hero_scores = "".join(
        f'<div class="score"><small>{m} score</small><b>{results[m]["scores"][best]:.3f}</b></div>' for m in methods)
    html = [CSS, '<div class="dss">',
            f'<div class="hero"><div><small>{escape(res["company"])} · recommended supplier</small>'
            f'<b>🏆 {winners[lead]}</b><div class="why">{why}</div></div><div class="scores">{hero_scores}</div></div>']

    # ---- tiles
    gap = f"{(scores[best] - scores[second]) / scores[second]:.0%}" if scores[second] > 0 else "n/a"
    if len(methods) == 2:
        agreement = ("Techniques agree", "✅ Yes" if agree else "⚠️ No",
                     "same winner" if agree else " vs ".join(winners.values()))
    else:
        agreement = ("Technique used", lead, "one technique selected")
    cr = res["ahp"]["criteria"]["cr"]
    if res["own"]:
        consistency = ("Weights", "✍️ Manual", "typed by the user, total = 1")
    else:
        consistency = ("Consistency ratio", f"{'✅' if cr <= 0.1 else '⚠️'} {cr:.3f}",
                       "acceptable (≤ 0.10)" if cr <= 0.1 else "revise the judgments")
    tiles = [(f"Lead over 2nd place ({lead})", gap, f"ahead of {names[second]}"), agreement, consistency,
             ("Compared", f"{len(names)} × {len(crit)}", "suppliers × criteria")]
    html.append('<div class="tiles">' + "".join(
        f'<div class="card tile"><small>{a}</small><b>{b}</b><span>{c}</span></div>' for a, b, c in tiles) + "</div>")

    # ---- leaderboard
    head = "".join(f"<th>{m} score</th><th>{m} rank</th>" for m in methods)
    rows = []
    for i in order:
        cells = ""
        for m in methods:
            s = results[m]["scores"]
            width = 100 * s[i] / s.max() if s.max() > 0 else 0
            cells += (f'<td><div class="barcell"><div class="track"><div class="fill" style="width:{width:.1f}%"></div></div>'
                      f'<span class="val">{s[i]:.3f}</span></div></td><td>{results[m]["rank"][i]}</td>')
        win = ' class="win"' if results[lead]["rank"][i] == 1 else ""
        rows.append(f'<tr{win}><td><span class="rank">{results[lead]["rank"][i]}</span></td><td>{names[i]}</td>{cells}</tr>')
    html.append(f'<div class="card"><h4>Supplier ranking</h4><div class="scroll"><table><tr><th>#</th><th>Supplier</th>{head}</tr>'
                + "".join(rows) + "</table></div></div>")

    # ---- weights and strengths
    bars = "".join(
        f'<div class="wrow"><span>{crit[j]}</span><div class="track"><div class="fill" style="width:{100 * w[j] / w.max():.1f}%">'
        f'</div></div><span class="val">{w[j]:.3f}</span></div>' for j in np.argsort(-w, kind="stable"))
    chips = lambda items, cls, empty: "".join(f'<span class="chip {cls}">{x}</span>' for x in items) or f"<p>{empty}</p>"
    html.append(f'<div class="two"><div class="card"><h4>Criteria weights (total = {w.sum():.3f})</h4>{bars}</div>'
                f'<div class="card"><h4>{names[best]}: strongest points</h4>{chips(strong, "good", "Not the best on any single criterion.")}'
                f'<h4 style="margin-top:14px">Weakest points</h4>{chips(weak, "bad", "Not the worst on any criterion.")}</div></div>')

    # ---- heatmap
    relative = np.where(benefit, data / data.max(axis=0), data.min(axis=0) / data)
    low = relative.min(axis=0)
    span = np.where(1 - low > 0, 1 - low, 1)
    scaled = np.where(1 - low > 0, (relative - low) / span, 1)
    head = "".join(f"<th>{c} {'↑' if benefit[j] else '↓'}<br>{units[j]}</th>" for j, c in enumerate(crit))
    rows = []
    for i in order:
        cells = ""
        for j in range(len(crit)):
            bg, fg = _shade(scaled[i, j])
            cells += f'<td style="background:{bg};color:{fg}">{data[i, j]:g}</td>'
        rows.append(f'<tr><td class="name">{names[i]}</td>{cells}</tr>')
    html.append('<div class="card"><h4>Performance by criterion (darker = better)</h4><div class="scroll">'
                f'<table class="heat"><tr><th>Supplier</th>{head}</tr>' + "".join(rows) + "</table></div></div></div>")
    return "".join(html)


def render(res):
    st.html(build_html(res))
