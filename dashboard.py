"""One-screen management dashboard built from the last calculation."""
import numpy as np
import plotly.graph_objects as go
import streamlit as st

import core

CRIT = core.CRITERIA
BLUE, GRAY = "#2a78d6", "#c9c8c1"
BLUES = [[0, "#eef5fe"], [0.5, "#86b6ef"], [1, "#104281"]]
NO_TOOLBAR = {"displayModeBar": False}


def _layout(fig, height):
    fig.update_layout(height=height, margin=dict(l=10, r=10, t=10, b=10), showlegend=False,
                      font=dict(size=14), plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)")
    return fig


def _bars(labels, values, highlight, text, height=300):
    """Horizontal bars, first label on top; the highlighted ones in blue, the rest gray."""
    fig = go.Figure(go.Bar(
        x=values, y=labels, orientation="h", text=text, textposition="outside", cliponaxis=False,
        marker=dict(color=[BLUE if h else GRAY for h in highlight], cornerradius=4),
        hovertemplate="%{y}: %{text}<extra></extra>"))
    fig.update_xaxes(visible=False, range=[0, float(max(values)) * 1.2])
    fig.update_yaxes(autorange="reversed", ticksuffix="  ")
    fig.update_layout(bargap=0.35)
    return _layout(fig, height)


def render(res):
    names, data, methods = res["names"], res["data"], res["methods"]
    a, t = res["ahp"], res["topsis"]
    results = {"AHP": a, "TOPSIS": t}
    lead = methods[0]
    scores, rank = results[lead]["scores"], results[lead]["rank"]
    order = np.argsort(rank, kind="stable")
    winners = {m: " / ".join(names[i] for i in np.where(results[m]["rank"] == 1)[0]) for m in methods}
    best = int(order[0])

    st.subheader(f"{res['company']}: supplier dashboard")

    # ---- headline cards
    cards = st.columns(4)
    cards[0].metric("Recommended supplier" if len(set(winners.values())) == 1 else f"Best by {lead}",
                    winners[lead], border=True)
    second = int(order[1])
    cards[1].metric(f"Lead over 2nd place ({lead})",
                    f"{(scores[best] - scores[second]) / scores[second]:.0%}" if scores[second] > 0 else "n/a",
                    help=f"Relative to the {lead} score of {names[second]}", border=True)
    if len(methods) == 2:
        agree = winners["AHP"] == winners["TOPSIS"]
        cards[2].metric("Do the two techniques agree?", "✅ Yes" if agree else "⚠️ No", border=True)
    else:
        cards[2].metric("Technique used", lead, border=True)
    cr = a["criteria"]["cr"]
    cards[3].metric("Consistency ratio (AHP)", f"{'✅' if cr <= 0.1 else '⚠️'} {cr:.3f}",
                    help="Judgments are acceptable when CR is 0.10 or less", border=True)

    if len(set(winners.values())) > 1:
        st.warning(" · ".join(f"**{m}** recommends **{w}**" for m, w in winners.items()))

    # ---- rankings: one chart per technique because their scales differ
    for col, m in zip(st.columns(len(methods)), methods):
        r = results[m]
        idx = np.argsort(r["rank"], kind="stable")
        with col.container(border=True):
            st.markdown(f"**Ranking by {m}**")
            st.plotly_chart(_bars([names[i] for i in idx], r["scores"][idx], r["rank"][idx] == 1,
                                  [f"{r['scores'][i]:.3f}" for i in idx]),
                            width="stretch", config=NO_TOOLBAR, key=f"dash_rank_{m}")

    left, right = st.columns([2, 3])
    # ---- weights
    w = a["criteria"]["weights"] if lead == "AHP" else t["weights"]
    wi = np.argsort(-w, kind="stable")
    with left.container(border=True):
        st.markdown("**What matters most (criteria weights)**")
        st.plotly_chart(_bars([CRIT[i] for i in wi], w[wi], w[wi] == w.max(), [f"{w[i]:.1%}" for i in wi], 340),
                        width="stretch", config=NO_TOOLBAR, key="dash_weights")
    # ---- heatmap: every supplier on every criterion
    benefit = np.array(core.IS_BENEFIT)
    relative = np.where(benefit, data / data.max(axis=0), data.min(axis=0) / data)
    with right.container(border=True):
        st.markdown("**Performance by criterion** (darker = closer to the best)")
        heat = go.Figure(go.Heatmap(
            z=relative[order], x=CRIT, y=[names[i] for i in order],
            text=[[f"{v:g}" for v in data[i]] for i in order], texttemplate="%{text}",
            colorscale=BLUES, zmax=1, showscale=False, xgap=2, ygap=2,
            customdata=relative[order] * 100,
            hovertemplate="%{y}<br>%{x}: %{text}<br>%{customdata:.0f}% of best<extra></extra>"))
        heat.update_yaxes(autorange="reversed", ticksuffix="  ")
        heat.update_xaxes(side="top")
        st.plotly_chart(_layout(heat, 340), width="stretch", config=NO_TOOLBAR, key="dash_heat")

    # ---- strengths and weaknesses of the leader
    strong, weak = [], []
    for j, c in enumerate(CRIT):
        col = data[:, j]
        if col[best] == (col.max() if benefit[j] else col.min()):
            strong.append(f"{c} ({col[best]:g} {core.UNITS[j]})")
        elif col[best] == (col.min() if benefit[j] else col.max()):
            weak.append(f"{c} ({col[best]:g} {core.UNITS[j]})")
    c1, c2 = st.columns(2)
    c1.success(f"**{names[best]} is best at:** " + (", ".join(strong) or "no single criterion"))
    c2.warning(f"**{names[best]} is weakest at:** " + (", ".join(weak) or "no criterion"))
