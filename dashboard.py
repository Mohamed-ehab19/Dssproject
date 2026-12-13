"""One-screen management dashboard: cards, charts and tables built from the last calculation."""
from html import escape

import numpy as np
import plotly.graph_objects as go
import streamlit as st

import ui


def _strengths(res, best):
    """Criteria where this supplier has the best or the worst value."""
    strong, weak = [], []
    for j, c in enumerate(res["criteria"]):
        col = res["data"][:, j]
        top, bottom = (col.max(), col.min()) if res["benefit"][j] else (col.min(), col.max())
        label = escape(f"{c}: {col[best]:g} {res['units'][j]}")
        if col[best] == top:
            strong.append(label)
        elif col[best] == bottom:
            weak.append(label)
    return strong, weak


def _show(fig, key, height):
    fig.update_layout(height=height, margin=dict(l=0, r=0, t=10, b=0),
                      paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, width="stretch", key=key, config={"displayModeBar": False})


def _kpis(items):
    cards = "".join(
        f'<div class="kpi" style="--c:{color};animation-delay:{k * .1:.1f}s"><div class="ico">{icon}</div><div>'
        f'<small>{label}</small><b>{value}</b><span class="sub">{note}</span></div></div>'
        for k, (color, icon, label, value, note) in enumerate(items))
    st.html(f'<div class="x"><div class="kpis">{cards}</div></div>')


def _go_to(tab):
    st.session_state.main_tab = tab


def render(res, results_tab):
    names, crit = res["names"], res["criteria"]
    safe = [escape(x) for x in names]
    methods = res["methods"]
    results = {"AHP": res["ahp"], "TOPSIS": res["topsis"]}
    w = res["ahp"]["weights"]
    winners = {m: " / ".join(safe[i] for i in np.where(results[m]["rank"] == 1)[0]) for m in methods}
    agree = len(set(winners.values())) == 1

    ui.hero(f"{res['company']} · {' + '.join(methods)}", "Decision overview",
            "Compare the suppliers and make a reliable choice using several criteria at once.")

    lead = methods[0]
    if len(methods) == 2:
        lead = st.segmented_control("Show the ranking by", methods, default=methods[0], required=True,
                                    key="dash_method")
    scores, rank = results[lead]["scores"], results[lead]["rank"]
    order = np.argsort(rank, kind="stable")
    best, second = int(order[0]), int(order[1])

    cr = res["ahp"]["criteria"]["cr"]
    if res["own"]:
        check = ("#12b886", "✍️", "Weights", "Manual", "typed by you, total = 1")
    else:
        check = ("#12b886" if cr <= 0.1 else "#ef4444", "🛡️", "Consistency ratio", f"{cr:.3f}",
                 "consistent and acceptable" if cr <= 0.1 else "above 0.10, revise the judgments")
    if len(methods) == 2:
        both = ("#f97316", "⚖️", "AHP and TOPSIS", "Agree" if agree else "Differ",
                "both pick the same winner" if agree else " vs ".join(winners.values()))
    else:
        both = ("#f97316", "⚖️", "Technique used", lead, "one technique selected")
    _kpis([("#7c5cf6", "🚚", "Alternatives", len(names), "suppliers compared"),
           ("#3b82f6", "📋", "Criteria", len(crit), "evaluation criteria"), check, both])

    # ---- weights, ranking, recommendation
    left, middle, right = st.columns([1.25, 1.05, .8])
    with left.container(key="card_weights", height="stretch"):
        st.html('<div class="x"><h4>Criteria weights</h4><span class="sub">Importance of each criterion. '
                'Point at a slice for details.</span></div>')
        main = int(np.argmax(w))
        fig = go.Figure(go.Pie(labels=crit, values=w, hole=.68, sort=False, textinfo="none",
                               marker=dict(colors=ui.COLORS), hovertemplate="%{label}: %{percent}<extra></extra>",
                               pull=[.05 if j == main else 0 for j in range(len(crit))]))
        fig.add_annotation(text=f"<b>{w[main]:.0%}</b><br>{escape(crit[main])}", showarrow=False,
                           font=dict(size=15), x=.5, y=.5)
        fig.update_layout(legend=dict(orientation="h", y=-.05, x=.5, xanchor="center"))
        _show(fig, "donut", 270)
        st.button("View AHP details →", on_click=_go_to, args=(results_tab,), key="to_weights")
    with middle.container(key="card_ranking", height="stretch"):
        medals = {1: "#facc15", 2: "#93c5fd", 3: "#fdba74"}
        color = ui.AHP if lead == "AHP" else ui.TOPSIS
        rows = "".join(
            f'<div class="row" style="animation-delay:{k * .08:.2f}s"><span class="medal" style="background:{medals.get(int(rank[i]), "#ddd6fe")}">'
            f'{rank[i]}</span><div class="nm">{safe[i]}<div class="bar" style="width:{100 * scores[i] / scores.max() if scores.max() > 0 else 0:.0f}%;'
            f'background:{color}"></div></div><span class="score">{scores[i]:.3f}</span></div>'
            for k, i in enumerate(order))
        st.html(f'<div class="x"><h4>🏆 Final ranking</h4><span class="sub">Ordered by the {lead} score</span>'
                f'<div>{rows}</div></div>')
        st.button("View full analysis →", on_click=_go_to, args=(results_tab,), key="to_ranking")
    right.html(f'<div class="x gold"><div class="cup">🏆</div><span class="ribbon">Recommended supplier</span>'
               f'<div class="name">{winners[lead]}</div><span class="pill">⭐ {lead} score <b>{scores[best]:.3f}</b></span>'
               f'<span class="sub">Runner-up: {safe[second]}</span></div>')

    # ---- comparison chart and insights
    left, right = st.columns([1.5, 1])
    with left.container(key="card_compare", height="stretch"):
        st.html('<div class="x"><h4>📊 Comparison analysis</h4><span class="sub">Click a name in the legend '
                'to hide or show it.</span></div>')
        fig = go.Figure([go.Bar(name=f"{m} score", x=[names[i] for i in order], y=results[m]["scores"][order],
                                marker=dict(color=ui.AHP if m == "AHP" else ui.TOPSIS, cornerradius=8),
                                text=[f"{v:.2f}" for v in results[m]["scores"][order]], textposition="outside",
                                cliponaxis=False) for m in methods])
        fig.update_layout(barmode="group", legend=dict(orientation="h", y=1.12, x=1, xanchor="right"))
        _show(fig, "compare_chart", 320)
    with right.container(key="card_insights", height="stretch"):
        strong, weak = _strengths(res, best)
        first = (f"{winners[lead]} ranks first in both AHP and TOPSIS." if len(methods) == 2 and agree
                 else f"{winners[lead]} ranks first by {lead}.")
        top2 = np.argsort(-w, kind="stable")[:2]
        lines = [("#7c5cf6", first),
                 ("#f97316", f"Main criteria: {escape(crit[top2[0]])} and {escape(crit[top2[1]])} "
                             f"({w[top2].sum():.1%} combined)."),
                 ("#12b886", f"{safe[best]} leads {safe[second]} by {scores[best] - scores[second]:.3f} "
                             f"{lead} points.")]
        insight = "".join(f'<div class="insight" style="--c:{c};animation-delay:{k * .12:.2f}s"><i>✓</i>{t}</div>'
                          for k, (c, t) in enumerate(lines))
        chips = lambda items, cls: "".join(f'<span class="chip {cls}">{x}</span>' for x in items) or \
            '<span class="sub">None</span>'
        st.html(f'<div class="x"><h4>💡 Key insights</h4>{insight}'
                f'<span class="sub">{safe[best]} is the best on:</span><div>{chips(strong, "good")}</div>'
                f'<span class="sub">and the weakest on:</span><div>{chips(weak, "bad")}</div></div>')

    # ---- performance table
    data, benefit = res["data"], res["benefit"]
    head = "".join(
        f'<th>{escape(c)} <span class="sub">({escape(res["units"][j])})</span><br>'
        + (f'<span class="hint chip good">↑ Higher is better</span>' if benefit[j]
           else f'<span class="hint chip bad">↓ Lower is better</span>') + "</th>"
        for j, c in enumerate(crit))
    target = [data[:, j].max() if benefit[j] else data[:, j].min() for j in range(len(crit))]
    rows = ""
    for i in order:
        cells = "".join(f'<td><span class="best">{v:g} ✓</span></td>' if v == target[j] else f"<td>{v:g}</td>"
                        for j, v in enumerate(data[i]))
        tag = '<span class="tag">🏆 #1</span>' if rank[i] == 1 else ""
        win = ' class="win"' if rank[i] == 1 else ""
        rows += f"<tr{win}><td>{safe[i]}{tag}</td>{cells}</tr>"
    with st.container(key="card_table"):
        st.html(f'<div class="x"><h4>Supplier performance data</h4><div class="scroll"><table><tr><th>Supplier</th>{head}</tr>'
                f'{rows}</table></div><span class="sub">✓ best value in the column · gold edge = current leader</span></div>')
