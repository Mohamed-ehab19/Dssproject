import importlib
from html import escape

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import core
import dashboard
import importer
import ui

# After an update, Streamlit can keep the old copies of these files in memory while running
# the new app.py (that causes a TypeError). Reloading them keeps all files in step.
for module in (core, ui, dashboard, importer):
    importlib.reload(module)

st.set_page_config(page_title="Optima · Supplier Selection DSS", layout="wide")

MAX_CRITERIA = 10
ss = st.session_state
if "criteria" not in ss:
    ss.criteria = [dict(id=i, name=c, unit=core.UNITS[i], benefit=core.IS_BENEFIT[i])
                   for i, c in enumerate(core.CRITERIA)]
    ss.next_id = len(core.CRITERIA)
    ss.vals = {(a, j): float(v) for a, row in enumerate(core.DEFAULT_DATA) for j, v in enumerate(row)}


def add_criterion():
    used = {c["name"] for c in ss.criteria} | {ss.get(f"cn{c['id']}") for c in ss.criteria}
    k = 1
    while f"New criterion {k}" in used:
        k += 1
    ss.criteria.append(dict(id=ss.next_id, name=f"New criterion {k}", unit="", benefit=True))
    ss.next_id += 1


def delete_criterion(cid):
    ss.criteria = [c for c in ss.criteria if c["id"] != cid]


def load_file(parsed):
    """Button callback: put the uploaded suppliers, criteria and numbers into the app."""
    ids = {c["name"]: c["id"] for c in ss.criteria}  # same name keeps its AHP judgments
    criteria = []
    for name, unit, benefit in zip(parsed["criteria"], parsed["units"], parsed["benefit"]):
        cid = ids.get(name)
        if cid is None:
            cid, ss.next_id = ss.next_id, ss.next_id + 1
        criteria.append(dict(id=cid, name=name, unit=unit, benefit=benefit))
        ss[f"cn{cid}"], ss[f"cu{cid}"] = name, unit
        ss[f"ct{cid}"] = "Benefit" if benefit else "Cost"
    ss.criteria = criteria
    ss.n_alt = len(parsed["names"])
    for i, name in enumerate(parsed["names"]):
        ss[f"name{i}"] = name
    ss.vals = {(i, c["id"]): float(parsed["data"][i, j])
               for i in range(len(parsed["names"])) for j, c in enumerate(criteria)}
    # old supplier judgments and typed weights belong to the old data
    for key in [k for k in ss.keys() if str(k).startswith("man") or (str(k)[:1] in ("m", "w") and str(k)[1:2].isdigit())]:
        del ss[key]
    ss.pop("layout", None)
    ss.pop("result", None)
    ss.loaded = f"Loaded {len(parsed['names'])} suppliers and {len(criteria)} criteria."

SCALE = [9, 8, 7, 6, 5, 4, 3, 2, 1, 1/2, 1/3, 1/4, 1/5, 1/6, 1/7, 1/8, 1/9]


def fmt_scale(v):
    return str(int(v)) if v >= 1 else f"1/{round(1 / v)}"


def saaty_select(label, default, key):
    idx = int(np.argmin([abs(v - default) for v in SCALE]))
    return st.selectbox(label, SCALE, index=idx, format_func=fmt_scale, key=key)


def table(values, index, columns, digits=4):
    st.dataframe(pd.DataFrame(values, index=index, columns=columns).style.format(f"{{:.{digits}f}}"),
                 width="stretch")


ui.style()
ui.brand()
st.title("Supplier Selection Decision Support System")
st.caption("AHP + TOPSIS · change any input, then press **Calculate** · "
           "Light / Dark mode: menu **⋮** (top right)")

TABS = ["A. Problem Definition", "B. Data Input", "C. Apply Techniques", "D. Results & Recommendation",
        "📊 Dashboard"]
tab_a, tab_b, tab_c, tab_d, tab_dash = st.tabs(TABS, key="main_tab", on_change="rerun")

# ---------------- A ----------------
with tab_a:
    ui.hero("Step A · Problem", "Define the problem", "Who is deciding, what is the question, and which suppliers are on the table.")
    company = st.text_input("Company name", core.DEFAULT_COMPANY)
    problem = st.text_area("Problem to solve", core.DEFAULT_PROBLEM)
    ss.setdefault("n_alt", len(core.DEFAULT_NAMES))
    n = int(st.number_input("Number of alternatives", importer.MIN_ITEMS, importer.MAX_ITEMS, key="n_alt"))
    cols = st.columns(4)
    names = []
    for i in range(n):
        ss.setdefault(f"name{i}",
                      core.DEFAULT_NAMES[i] if i < len(core.DEFAULT_NAMES) else f"Supplier {i + 1}")
        names.append(cols[i % 4].text_input(f"Alternative {i + 1}", key=f"name{i}").strip())
    names_ok = all(names) and len(set(names)) == n
    if not names_ok:
        st.error("Every alternative needs a different, non-empty name.")
        names = [f"{x or 'Supplier'} ({i + 1})" for i, x in enumerate(names)]

# ---------------- B ----------------
with tab_b:
    ui.hero("Step B · Data", "Criteria and performance data", "Upload an Excel file or type the numbers, then compare the criteria in pairs.")
    with st.expander("📂 Load the data from an Excel file", expanded=True):
        st.caption("First column: supplier names. One column per criterion. "
                   "Add a **Type** row (Benefit / Cost) and, if you like, a **Unit** row.")
        template_slot = st.empty()
        upload = st.file_uploader("Upload an Excel or CSV file", type=["xlsx", "xlsm", "csv"])
        if upload is not None:
            try:
                parsed = importer.read_file(upload, upload.name)
            except ValueError as exc:
                st.error(str(exc))
            else:
                st.dataframe(pd.DataFrame(parsed["data"], columns=parsed["criteria"],
                                          index=pd.Index(parsed["names"], name="Supplier")), width="stretch")
                if parsed["assumed"]:
                    st.warning("The file has no Type row, so every criterion is treated as **Benefit**. "
                               "After loading, set the Cost ones below.")
                st.button("✅ Use this data", type="primary", on_click=load_file, args=(parsed,))
        if "loaded" in ss:
            st.success(ss.pop("loaded") + " Check them below, review the pairwise comparisons, then Calculate.")

    st.subheader("1) Decision criteria")
    st.caption("Rename, delete or add criteria. **Benefit** = higher is better, **Cost** = lower is better.")
    head = st.columns([4, 3, 2, 1])
    for col, label in zip(head, ["Criterion", "Unit", "Type", ""]):
        col.markdown(f"**{label}**" if label else "")
    for c in ss.criteria:
        cid = c["id"]
        cols = st.columns([4, 3, 2, 1])
        ss.setdefault(f"cn{cid}", c["name"])
        ss.setdefault(f"cu{cid}", c["unit"])
        ss.setdefault(f"ct{cid}", "Benefit" if c["benefit"] else "Cost")
        c["name"] = cols[0].text_input("Criterion", key=f"cn{cid}", label_visibility="collapsed").strip()
        c["unit"] = cols[1].text_input("Unit", key=f"cu{cid}", label_visibility="collapsed").strip()
        kind = cols[2].selectbox("Type", ["Benefit", "Cost"], key=f"ct{cid}", label_visibility="collapsed")
        c["benefit"] = kind == "Benefit"
        cols[3].button("🗑️", key=f"del{cid}", on_click=delete_criterion, args=(cid,),
                       disabled=len(ss.criteria) <= 2, help="Delete this criterion")
    st.button("➕ Add criterion", on_click=add_criterion, disabled=len(ss.criteria) >= MAX_CRITERIA)

    ids = [c["id"] for c in ss.criteria]
    CRIT = [c["name"] for c in ss.criteria]
    UNITS = [c["unit"] for c in ss.criteria]
    BENEFIT = [c["benefit"] for c in ss.criteria]
    m = len(CRIT)
    reserved = {"", "Supplier", "Alternative", "Score", "Weight", "Sum", "_index"}
    crit_ok = len(set(CRIT)) == m and not reserved.intersection(CRIT)
    if not crit_ok:
        st.error("Every criterion needs a different, non-empty name "
                 "(Supplier, Alternative, Score, Weight and Sum are reserved).")
        CRIT = [f"{x or 'Criterion'} ({i + 1})" for i, x in enumerate(CRIT)]

    st.subheader("2) Performance data")
    # The editor gets a fresh table only when names or criteria change, so typed values survive.
    layout = (tuple(names), tuple(ids), tuple(CRIT))
    if ss.get("layout") != layout:
        ss.base = [[ss.vals.get((i, cid)) for cid in ids] for i in range(n)]
        ss.layout = layout
        ss.version = ss.get("version", 0) + 1
    start = pd.DataFrame(ss.base, columns=CRIT, index=pd.Index(names, name="Supplier"), dtype=float)
    edited = st.data_editor(
        start, key=f"data{ss.version}", width="stretch",
        column_config={"_index": st.column_config.TextColumn("Supplier", disabled=True),
                       **{c: st.column_config.NumberColumn(c, min_value=0.01) for c in CRIT}})
    data = edited.to_numpy(float)
    for i in range(n):
        for j, cid in enumerate(ids):
            ss.vals[(i, cid)] = float(data[i, j]) if np.isfinite(data[i, j]) else None
    data_ok = bool(np.isfinite(data).all() and (data[np.isfinite(data)] > 0).all())
    if not data_ok:
        st.error("Fill in every cell with a number greater than zero (new criteria start empty).")
    template_slot.download_button(
        "⬇️ Download the Excel template (current data)",
        importer.template(names, CRIT, UNITS, BENEFIT, data), "supplier_data.xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    st.subheader("3) Criteria pairwise comparison (AHP, Saaty scale)")
    st.caption("1 = equal · 3 = moderate · 5 = strong · 7 = very strong · 9 = extreme. "
               "A fraction means the second criterion is the more important one.")
    pairs, cols, k = {}, st.columns(2), 0
    for i in range(m):
        for j in range(i + 1, m):
            default = core.DEFAULT_PAIRS.get((ids[i], ids[j]), 1)
            with cols[k % 2]:
                pairs[(i, j)] = saaty_select(f"{CRIT[i]}  vs  {CRIT[j]}", default, f"p{ids[i]}_{ids[j]}")
            k += 1
    crit_matrix = core.pairwise_matrix(len(CRIT), pairs)
    live = core.ahp_priorities(crit_matrix)
    if live["cr"] <= 0.1:
        st.success(f"Consistency Ratio = {live['cr']:.4f} ≤ 0.10, the judgments are consistent.")
    else:
        st.error(f"Consistency Ratio = {live['cr']:.4f} > 0.10. Please revise the judgments.")

    st.subheader("4) Optional: judge alternatives by hand (AHP)")
    st.caption("By default AHP builds the supplier comparisons from the data above. "
               "Tick a criterion to replace them with your own Saaty judgments.")
    manual = {}
    for j, c in enumerate(CRIT):
        if st.checkbox(f"Manual comparison for {c}", key=f"man{ids[j]}"):
            upper = {}
            with st.expander(f"Which supplier is better on {c}?", expanded=True):
                cols = st.columns(2)
                k = 0
                for a in range(n):
                    for b in range(a + 1, n):
                        with cols[k % 2]:
                            upper[(a, b)] = saaty_select(f"{names[a]}  vs  {names[b]}", 1, f"m{n}_{ids[j]}_{a}_{b}")
                        k += 1
            manual[j] = core.pairwise_matrix(n, upper)
            manual_cr = core.ahp_priorities(manual[j])["cr"]
            if manual_cr > 0.1:
                st.error(f"Consistency Ratio of your {c} judgments = {manual_cr:.4f} > 0.10. Please revise them.")

# ---------------- C ----------------
with tab_c:
    ui.hero("Step C · Techniques", "Apply AHP and TOPSIS", "Choose the techniques and the weights, then press Calculate.")
    methods = st.multiselect("Techniques to apply", ["AHP", "TOPSIS"], ["AHP", "TOPSIS"])
    source = st.radio("Criteria weights (used by both techniques)",
                      ["Calculate them from the pairwise comparisons (AHP)", "Enter my own weights"])
    own = None
    weights_ok = True
    if source == "Enter my own weights":
        st.caption("Type each weight as a decimal (for example 0.25). The total must be exactly 1.")
        # start from an equal split that adds up to 1; a newly added criterion starts at 0
        fresh = not any(f"w{cid}" in ss for cid in ids)
        for j, cid in enumerate(ids):
            if f"w{cid}" not in ss:
                share = round(1 / m, 3)
                ss[f"w{cid}"] = (share if j < m - 1 else round(1 - share * (m - 1), 3)) if fresh else 0.0
            else:
                ss[f"w{cid}"] = ss[f"w{cid}"]
        cols = st.columns(min(m, 5))
        own = [cols[j % len(cols)].number_input(CRIT[j], 0.0, 1.0, step=0.01, format="%.3f", key=f"w{ids[j]}")
               for j in range(m)]
        total = round(sum(own), 6)
        weights_ok = total == 1
        if weights_ok:
            st.success("Total = 1.000 ✅")
        else:
            gap = f"reduce by {total - 1:.3f}" if total > 1 else f"add {1 - total:.3f}"
            st.error(f"Total = {total:.3f}. It must be exactly 1.000 ({gap}).")

    signature = repr((company, problem, names, CRIT, UNITS, BENEFIT, data.tolist(), crit_matrix.tolist(),
                      {k: v.tolist() for k, v in manual.items()}, own, methods))
    # AHP weights feed both techniques, so inconsistent judgments block the calculation
    # (unless the user typed his own weights). Inconsistent manual supplier judgments always block it.
    cr_ok = own is not None or live["cr"] <= 0.1
    manual_ok = all(core.ahp_priorities(mx)["cr"] <= 0.1 for mx in manual.values())
    if not cr_ok:
        st.error(f"Cannot calculate: the criteria Consistency Ratio is {live['cr']:.4f} (> 0.10). "
                 "Revise the pairwise comparisons in tab B, or choose \"Enter my own weights\".")
    if not manual_ok:
        st.error("Cannot calculate: some manual supplier judgments have a Consistency Ratio above 0.10 (see tab B).")
    ready = names_ok and crit_ok and data_ok and weights_ok and cr_ok and manual_ok and bool(methods)
    if st.button("🧮 Calculate", type="primary", disabled=not ready):
        a = core.ahp(data, crit_matrix, BENEFIT, manual, own)
        w = a["weights"]
        st.session_state.result = dict(
            signature=signature, company=company, names=list(names), data=data.copy(),
            criteria=list(CRIT), units=list(UNITS), benefit=list(BENEFIT),
            methods=list(methods), ahp=a, topsis=core.topsis(data, w, BENEFIT),
            lib=core.topsis_pymcdm(data, w, BENEFIT), own=own is not None, manual=sorted(manual))
        st.success("Done. Open **📊 Dashboard** for the overview or tab **D** for details.")

# ---------------- Dashboard (before D, because D may stop the script) ----------------
with tab_dash:
    res = st.session_state.get("result")
    if res is None:
        st.info("Enter the data, then press **Calculate** in tab C to build the dashboard.")
    else:
        if res["signature"] != signature:
            st.warning("Inputs changed since the last calculation. Press **Calculate** again (tab C).")
        dashboard.render(res, TABS[3])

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
    CRIT, UNITS, BENEFIT = res["criteria"], res["units"], res["benefit"]
    m_count = len(CRIT)
    ui.hero("Step D · Results", "Results and recommendation", "The ranking, the reasons behind it and every calculation step.")
    st.subheader(f"Recommendation for {res['company']}")
    winners = {m: " / ".join(names[i] for i in np.where(results[m]["rank"] == 1)[0]) for m in methods}
    banner_slot = st.empty()

    lead = methods[0]
    top = int(np.argmax(results[lead]["scores"]))
    w = a["weights"]
    main = int(np.argmax(w))
    lines = []
    for j, c in enumerate(CRIT):
        col = res["data"][:, j]
        best_val = col.max() if BENEFIT[j] else col.min()
        order = 1 + int((col > col[top]).sum() if BENEFIT[j] else (col < col[top]).sum())
        note = "the best of all" if col[top] == best_val else f"rank {order} of {len(col)}"
        lines.append(f"- **{c}** (weight {w[j]:.1%}): {col[top]:g} {UNITS[j]}, {note}")
    nums = "".join(f'<span class="num"><b>{results[m]["scores"].max():.4f}</b><br>{m} score</span>' for m in methods)
    best_by = " · ".join(f"Best by {m}: {winners[m]}" for m in methods)
    banner_slot.html(
        f'<div class="x"><div class="duo"><div class="winner"><div><div class="label">Recommended supplier</div>'
        f'<div class="name">🏆 {escape(winners[lead])}</div><div>{escape(best_by)}</div></div><div>{nums}</div></div>'
        f'<div class="why"><div class="sub">MOST IMPORTANT CRITERION</div><h4>{escape(CRIT[main])}</h4>'
        f'<span class="chip bad">weight {w[main]:.1%}</span></div></div></div>')
    with st.container(key="card_why"):
        st.markdown(f"**Why {names[top]}?** The most important criterion here is **{CRIT[main]}** "
                    f"({w[main]:.1%}). Performance of {names[top]}:\n" + "\n".join(lines))
    if not res["own"] and a["criteria"]["cr"] > 0.1:
        st.error("Warning: criteria judgments are inconsistent (CR > 0.10), so do not rely on the AHP weights.")
    for j in res["manual"]:
        if a["alternatives"][j]["cr"] > 0.1:
            st.error(f"Manual judgments for {CRIT[j]} are inconsistent (CR = {a['alternatives'][j]['cr']:.3f}).")

    st.subheader("Ranking of alternatives")
    rank = pd.DataFrame({"Alternative": names})
    for m in methods:
        rank[f"{m} score"] = results[m]["scores"]
        rank[f"{m} rank"] = results[m]["rank"]
    for col, m in zip(st.columns(len(methods)), methods):
        rows = "".join(
            f'<tr class="{"win" if results[m]["rank"][i] == 1 else ""}"><td>#{results[m]["rank"][i]}</td>'
            f'<td>{escape(names[i])}</td><td><b>{results[m]["scores"][i]:.4f}</b></td></tr>'
            for i in np.argsort(results[m]["rank"], kind="stable"))
        with col.container(key=f"card_rank_{m}"):
            st.html(f'<div class="x"><h4>{m} ranking</h4><table><tr><th>Rank</th><th>Supplier</th><th>Score</th></tr>'
                    f'{rows}</table></div>')

    cols = st.columns(len(methods))
    for col, m in zip(cols, methods):
        d = pd.DataFrame({"Alternative": names, "Score": results[m]["scores"]}).sort_values("Score")
        fig = px.bar(d, x="Score", y="Alternative", orientation="h", title=f"{m} scores", text_auto=".3f",
                     color_discrete_sequence=[ui.AHP if m == "AHP" else ui.TOPSIS])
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
            st.markdown("**Why can they differ?** AHP compares suppliers by ratios, so a small percentage "
                        "gap stays small, then adds up weighted shares. TOPSIS measures where each supplier sits between the "
                        "best and the worst value, so the worst value is at the extreme even if the gap is small.")
            if res["manual"]:
                st.markdown("Note: the two methods are also using different inputs here "
                            "(manual AHP judgments).")

    st.subheader("Charts")
    w = a["weights"]
    c1, c2 = st.columns(2)
    wi = np.argsort(w, kind="stable")
    fig = px.bar(x=w[wi], y=[CRIT[i] for i in wi], orientation="h", text=[f"{w[i]:.3f}" for i in wi],
                 title="Criteria weights (total = 1)", labels={"x": "Weight", "y": ""},
                 color_discrete_sequence=[ui.AHP])
    c1.plotly_chart(fig, width="stretch")
    # at most 8 colours: the smallest criteria are grouped as "Other"
    big = list(np.argsort(-w, kind="stable"))
    shown = big if m_count <= 8 else big[:7]
    contrib = pd.DataFrame({CRIT[i]: a["contribution"][:, i] for i in shown})
    if m_count > 8:
        contrib["Other"] = a["contribution"][:, big[7:]].sum(axis=1)
    parts = list(contrib.columns)
    contrib["Alternative"] = names
    c2.plotly_chart(px.bar(contrib, x="Alternative", y=parts, title="What builds each AHP score",
                           color_discrete_map={**{c: ui.COLORS[i] for i, c in enumerate(CRIT)}, "Other": "#94a3b8"},
                           labels={"value": "Points", "variable": "Criterion"}), width="stretch")

    st.subheader("Sensitivity analysis: what if one criterion mattered more or less?")
    j = CRIT.index(st.selectbox("Criterion to vary", CRIT, index=0))
    method = st.radio("Method", methods, horizontal=True)
    base_w = a["weights"]
    rows = []
    for new in np.linspace(0, 0.9, 46):
        rest = np.delete(base_w, j).sum()
        nw = base_w * ((1 - new) / rest) if rest > 0 else np.full(m_count, (1 - new) / (m_count - 1))
        nw[j] = new
        nw = nw / nw.sum()  # removes floating-point drift
        s = a["local"] @ nw if method == "AHP" else core.topsis(res["data"], nw, BENEFIT)["scores"]
        rows += [{"Weight": new, "Alternative": nm, "Score": v} for nm, v in zip(names, s)]
    fig = px.line(pd.DataFrame(rows), x="Weight", y="Score", color="Alternative",
                  color_discrete_sequence=ui.COLORS)
    fig.add_vline(x=float(base_w[j]), line_dash="dash", annotation_text="current")
    fig.update_xaxes(tickformat=".0%", title=f"Weight of {CRIT[j]}")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Step-by-step calculations")
    if "AHP" in methods:
        with st.expander("AHP steps"):
            c = a["criteria"]
            st.markdown("**Step 1. Criteria pairwise matrix** (bottom row = column sums)")
            table(np.vstack([c["matrix"], c["col_sum"]]), CRIT + ["Sum"], CRIT)
            if res["own"]:
                st.info("You typed your own weights, so steps 1-3 are shown for reference and are not used.")
            st.markdown("**Step 2. Divide each cell by its column sum. Row average = weight**")
            table(np.column_stack([c["normalized"], c["weights"]]), CRIT, CRIT + ["Weight"])
            st.markdown("**Step 3. Consistency check**")
            table(np.column_stack([c["weighted_sum"], c["weights"], c["lambdas"]]), CRIT,
                  ["Weighted sum (A·w)", "Weight", "λ"])
            st.latex(rf"\lambda_{{max}}={c['lambda_max']:.4f}\quad CI=\frac{{\lambda_{{max}}-n}}{{n-1}}={c['ci']:.4f}"
                     rf"\quad CR=\frac{{CI}}{{RI={c['ri']}}}={c['cr']:.4f}")
            st.markdown(f"**Weights used** (total = {a['weights'].sum():.4f})")
            table(a["weights"][None, :], ["Weight"], CRIT)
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
