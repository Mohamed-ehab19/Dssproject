import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import core
import dashboard

st.set_page_config(page_title="Supplier Selection DSS", page_icon="🍗", layout="wide")

CRIT = core.CRITERIA
COLORS = dict(zip(CRIT, ["#2563eb", "#16a34a", "#f59e0b", "#dc2626", "#7c3aed"]))
SCALE = [9, 8, 7, 6, 5, 4, 3, 2, 1, 1/2, 1/3, 1/4, 1/5, 1/6, 1/7, 1/8, 1/9]


def fmt_scale(v):
    return str(int(v)) if v >= 1 else f"1/{round(1 / v)}"


def saaty_select(label, default, key):
    idx = int(np.argmin([abs(v - default) for v in SCALE]))
    return st.selectbox(label, SCALE, index=idx, format_func=fmt_scale, key=key)


def table(values, index, columns, digits=4):
    st.dataframe(pd.DataFrame(values, index=index, columns=columns).style.format(f"{{:.{digits}f}}"),
                 width="stretch")


st.title("🍗 Supplier Selection Decision Support System")
st.caption("AHP + TOPSIS · change any input, then press **Calculate**")

tab_a, tab_b, tab_c, tab_d, tab_dash = st.tabs(
    ["A. Problem Definition", "B. Data Input", "C. Apply Techniques", "D. Results & Recommendation",
     "📊 Dashboard"])

# ---------------- A ----------------
with tab_a:
    company = st.text_input("Company name", core.DEFAULT_COMPANY)
    problem = st.text_area("Problem to solve", core.DEFAULT_PROBLEM)
    n = int(st.number_input("Number of alternatives", 2, 8, len(core.DEFAULT_NAMES)))
    cols = st.columns(4)
    names = []
    for i in range(n):
        default = core.DEFAULT_NAMES[i] if i < len(core.DEFAULT_NAMES) else f"Supplier {i + 1}"
        names.append(cols[i % 4].text_input(f"Alternative {i + 1}", default, key=f"name{i}").strip())
    names_ok = all(names) and len(set(names)) == n
    if not names_ok:
        st.error("Every alternative needs a different, non-empty name.")
        names = [f"{x or 'Supplier'} ({i + 1})" for i, x in enumerate(names)]

# ---------------- B ----------------
with tab_b:
    st.subheader("1) Performance data")
    st.dataframe(pd.DataFrame({"Criterion": CRIT, "Unit": core.UNITS,
                               "Type": ["Benefit ↑" if b else "Cost ↓" for b in core.IS_BENEFIT]}),
                 hide_index=True, width="stretch")
    # The editor gets a fresh table only when names change, so typed values survive renaming.
    ss = st.session_state
    if ss.get("data_names") != names:
        old = ss.get("current", core.DEFAULT_DATA)
        ss.base = [list(old[i]) if i < len(old) else
                   (core.DEFAULT_DATA[i] if i < len(core.DEFAULT_DATA) else [100, 7.5, 24, 5, 180])
                   for i in range(n)]
        ss.data_names = list(names)
        ss.version = ss.get("version", 0) + 1
    start = pd.DataFrame(ss.base, columns=CRIT, index=pd.Index(names, name="Supplier"), dtype=float)
    edited = st.data_editor(
        start, key=f"data{ss.version}", width="stretch",
        column_config={"_index": st.column_config.TextColumn("Supplier", disabled=True),
                       **{c: st.column_config.NumberColumn(c, min_value=0.01, required=True) for c in CRIT}})
    data = edited.to_numpy(float)
    ss.current = data.tolist()
    data_ok = bool(np.isfinite(data).all() and (data > 0).all())
    if not data_ok:
        st.error("All values must be filled in and greater than zero.")

    st.subheader("2) Criteria pairwise comparison (AHP, Saaty scale)")
    st.caption("1 = equal · 3 = moderate · 5 = strong · 7 = very strong · 9 = extreme. "
               "A fraction means the second criterion is the more important one.")
    pairs, cols = {}, st.columns(2)
    for k, (i, j) in enumerate(core.DEFAULT_PAIRS):
        with cols[k % 2]:
            pairs[(i, j)] = saaty_select(f"{CRIT[i]}  vs  {CRIT[j]}", core.DEFAULT_PAIRS[(i, j)], f"p{i}{j}")
    crit_matrix = core.pairwise_matrix(len(CRIT), pairs)
    live = core.ahp_priorities(crit_matrix)
    if live["cr"] <= 0.1:
        st.success(f"Consistency Ratio = {live['cr']:.4f} ≤ 0.10, the judgments are consistent.")
    else:
        st.error(f"Consistency Ratio = {live['cr']:.4f} > 0.10. Please revise the judgments.")

    st.subheader("3) Optional: judge alternatives by hand (AHP)")
    st.caption("By default AHP builds the supplier comparisons from the data above. "
               "Tick a criterion to replace them with your own Saaty judgments.")
    manual = {}
    for j, c in enumerate(CRIT):
        if st.checkbox(f"Manual comparison for {c}", key=f"man{j}"):
            upper = {}
            with st.expander(f"Which supplier is better on {c}?", expanded=True):
                cols = st.columns(2)
                k = 0
                for a in range(n):
                    for b in range(a + 1, n):
                        with cols[k % 2]:
                            upper[(a, b)] = saaty_select(f"{names[a]}  vs  {names[b]}", 1, f"m{n}_{j}_{a}_{b}")
                        k += 1
            manual[j] = core.pairwise_matrix(n, upper)

# ---------------- C ----------------
with tab_c:
    methods = st.multiselect("Techniques to apply", ["AHP", "TOPSIS"], ["AHP", "TOPSIS"])
    source = st.radio("Weights used by TOPSIS", ["Weights calculated by AHP", "Enter my own weights"])
    own = None
    if source == "Enter my own weights":
        cols = st.columns(len(CRIT))
        own = [cols[j].number_input(c, 0.0, 100.0, 20.0, 1.0, key=f"w{j}") for j, c in enumerate(CRIT)]
        st.caption(f"Total = {sum(own):.0f}. The weights are rescaled to add up to 100%.")
    weights_ok = own is None or sum(own) > 0
    if not weights_ok:
        st.error("At least one weight must be above zero.")

    signature = repr((company, problem, names, data.tolist(), crit_matrix.tolist(),
                      {k: v.tolist() for k, v in manual.items()}, own, methods))
    ready = names_ok and data_ok and weights_ok and bool(methods)
    if st.button("🧮 Calculate", type="primary", disabled=not ready):
        a = core.ahp(data, crit_matrix, manual)
        w = a["criteria"]["weights"] if own is None else np.array(own)
        st.session_state.result = dict(
            signature=signature, company=company, names=list(names), data=data.copy(),
            methods=list(methods), ahp=a, topsis=core.topsis(data, w),
            lib=core.topsis_pymcdm(data, w), own=own is not None, manual=sorted(manual))
        st.success("Done. Open **📊 Dashboard** for the overview or tab **D** for details.")

# ---------------- Dashboard (before D, because D may stop the script) ----------------
with tab_dash:
    res = st.session_state.get("result")
    if res is None:
        st.info("Enter the data, then press **Calculate** in tab C to build the dashboard.")
    else:
        if res["signature"] != signature:
            st.warning("Inputs changed since the last calculation. Press **Calculate** again (tab C).")
        dashboard.render(res)

# ---------------- D ----------------
with tab_d:
    res = st.session_state.get("result")
    if res is None:
        st.info("Press **Calculate** in tab C to see the results.")
        st.stop()
    if res["signature"] != signature:
        st.warning("Inputs changed since the last calculation. Press **Calculate** again (tab C).")

    names, a, t, methods = res["names"], res["ahp"], res["topsis"], res["methods"]
    results = {"AHP": a, "TOPSIS": t}
    st.subheader(f"Recommendation for {res['company']}")
    cols = st.columns(len(methods))
    winners = {}
    for col, m in zip(cols, methods):
        best = [names[i] for i in np.where(results[m]["rank"] == 1)[0]]
        winners[m] = " / ".join(best)
        col.metric(f"Best by {m}", winners[m], f"score {results[m]['scores'].max():.4f}", delta_color="off", delta_arrow="off")

    lead = methods[0]
    top = int(np.argmax(results[lead]["scores"]))
    w = a["criteria"]["weights"] if lead == "AHP" else t["weights"]
    main = int(np.argmax(w))
    lines = []
    for j, c in enumerate(CRIT):
        col = res["data"][:, j]
        best_val = col.max() if core.IS_BENEFIT[j] else col.min()
        order = 1 + int((col > col[top]).sum() if core.IS_BENEFIT[j] else (col < col[top]).sum())
        note = "the best of all" if col[top] == best_val else f"rank {order} of {len(col)}"
        lines.append(f"- **{c}** (weight {w[j]:.1%}): {col[top]:g} {core.UNITS[j]}, {note}")
    st.markdown(f"**Why {names[top]}?** The most important criterion here is **{CRIT[main]}** "
                f"({w[main]:.1%}). Performance of {names[top]}:\n" + "\n".join(lines))
    if a["criteria"]["cr"] > 0.1:
        st.error("Warning: criteria judgments are inconsistent (CR > 0.10), so do not rely on the AHP weights.")
    for j in res["manual"]:
        if a["alternatives"][j]["cr"] > 0.1:
            st.error(f"Manual judgments for {CRIT[j]} are inconsistent (CR = {a['alternatives'][j]['cr']:.3f}).")

    st.subheader("Ranking of alternatives")
    rank = pd.DataFrame({"Alternative": names})
    for m in methods:
        rank[f"{m} score"] = results[m]["scores"]
        rank[f"{m} rank"] = results[m]["rank"]
    st.dataframe(rank.sort_values(f"{lead} rank").style.format({f"{m} score": "{:.4f}" for m in methods}),
                 hide_index=True, width="stretch")

    cols = st.columns(len(methods))
    for col, m in zip(cols, methods):
        d = pd.DataFrame({"Alternative": names, "Score": results[m]["scores"]}).sort_values("Score")
        fig = px.bar(d, x="Score", y="Alternative", orientation="h", title=f"{m} scores", text_auto=".3f")
        col.plotly_chart(fig, width="stretch")

    if len(methods) == 2:
        same = winners["AHP"] == winners["TOPSIS"]
        order_same = (a["rank"] == t["rank"]).all()
        st.subheader("Comparison of the two techniques")
        if same:
            st.success(f"Both techniques recommend **{winners['AHP']}**"
                       + (" and give the same full ranking." if order_same else
                          ", but some lower ranks differ."))
        else:
            st.warning(f"AHP recommends **{winners['AHP']}** while TOPSIS recommends **{winners['TOPSIS']}**.")
        if not order_same:
            st.markdown("**Why can they differ?** AHP compares suppliers by ratios (105 vs 92 EGP is only a 14% "
                        "gap) and adds up weighted shares. TOPSIS measures where each supplier sits between the "
                        "best and the worst value, so the most expensive one is at the extreme even if the gap is small.")
            if res["own"] or res["manual"]:
                st.markdown("Note: the two methods are also using different inputs here "
                            "(own TOPSIS weights or manual AHP judgments).")

    st.subheader("Charts")
    c1, c2 = st.columns(2)
    c1.plotly_chart(px.pie(names=CRIT, values=a["criteria"]["weights"], title="Criteria weights (AHP)", hole=0.45,
                           color=CRIT, color_discrete_map=COLORS),
                    width="stretch")
    contrib = pd.DataFrame(a["contribution"], columns=CRIT)
    contrib["Alternative"] = names
    c2.plotly_chart(px.bar(contrib, x="Alternative", y=CRIT, title="What builds each AHP score",
                           color_discrete_map=COLORS),
                    width="stretch")

    st.subheader("Sensitivity analysis: what if one criterion mattered more or less?")
    j = CRIT.index(st.selectbox("Criterion to vary", CRIT, index=0))
    method = st.radio("Method", methods, horizontal=True)
    base_w = a["criteria"]["weights"] if method == "AHP" else t["weights"]
    rows = []
    for new in np.linspace(0, 0.9, 46):
        rest = np.delete(base_w, j).sum()
        nw = base_w * ((1 - new) / rest) if rest > 0 else np.full(len(CRIT), (1 - new) / (len(CRIT) - 1))
        nw[j] = new
        s = a["local"] @ nw if method == "AHP" else core.topsis(res["data"], nw)["scores"]
        rows += [{"Weight": new, "Alternative": nm, "Score": v} for nm, v in zip(names, s)]
    fig = px.line(pd.DataFrame(rows), x="Weight", y="Score", color="Alternative")
    fig.add_vline(x=float(base_w[j]), line_dash="dash", annotation_text="current")
    fig.update_xaxes(tickformat=".0%", title=f"Weight of {CRIT[j]}")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Step-by-step calculations")
    if "AHP" in methods:
        with st.expander("AHP steps"):
            c = a["criteria"]
            st.markdown("**Step 1. Criteria pairwise matrix** (bottom row = column sums)")
            table(np.vstack([c["matrix"], c["col_sum"]]), CRIT + ["Sum"], CRIT)
            st.markdown("**Step 2. Divide each cell by its column sum. Row average = weight**")
            table(np.column_stack([c["normalized"], c["weights"]]), CRIT, CRIT + ["Weight"])
            st.markdown("**Step 3. Consistency check**")
            table(np.column_stack([c["weighted_sum"], c["weights"], c["lambdas"]]), CRIT,
                  ["Weighted sum (A·w)", "Weight", "λ"])
            st.latex(rf"\lambda_{{max}}={c['lambda_max']:.4f}\quad CI=\frac{{\lambda_{{max}}-n}}{{n-1}}={c['ci']:.4f}"
                     rf"\quad CR=\frac{{CI}}{{RI={c['ri']}}}={c['cr']:.4f}")
            st.markdown("**Step 4. Priority of each supplier under each criterion**")
            table(a["local"], names, CRIT)
            st.markdown("**Step 5. Final score = Σ (supplier priority × criterion weight)**")
            table(np.column_stack([a["contribution"], a["scores"]]), names, CRIT + ["Score"])
            st.markdown("**Verification: exact eigenvector weights vs. our column-average weights**")
            ev = core.eigen_weights(c["matrix"])
            table(np.column_stack([c["weights"], ev, c["weights"] - ev]), CRIT,
                  ["Column average", "Eigenvector", "Difference"])
    if "TOPSIS" in methods:
        with st.expander("TOPSIS steps"):
            st.markdown("**Step 1. Decision matrix**")
            table(res["data"], names, CRIT, 2)
            st.markdown("**Step 2. Normalise: r = x / √Σx²**")
            table(np.vstack([t["normalized"], t["norms"]]), names + ["√Σx²"], CRIT)
            st.markdown("**Step 3. Weighted matrix: v = w × r**")
            table(np.vstack([t["weighted"], t["weights"]]), names + ["Weight w"], CRIT)
            st.markdown("**Step 4. Ideal best (A⁺) and ideal worst (A⁻)**")
            table(np.vstack([t["best"], t["worst"]]), ["A⁺", "A⁻"], CRIT)
            st.markdown("**Step 5. Distances and closeness: C = D⁻ / (D⁺ + D⁻)**")
            table(np.column_stack([t["d_best"], t["d_worst"], t["scores"]]), names, ["D⁺", "D⁻", "C"])
            st.markdown("**Verification: our step-by-step result vs. the PyMCDM library**")
            table(np.column_stack([t["scores"], res["lib"], t["scores"] - res["lib"]]), names,
                  ["Our code", "PyMCDM", "Difference"], 6)

    st.download_button("⬇️ Download ranking (CSV)", rank.to_csv(index=False), "ranking.csv", "text/csv")
