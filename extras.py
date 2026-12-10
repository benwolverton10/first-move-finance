"""Maps, sensitivity analysis and a portable county comparison."""

import json
from io import BytesIO
from pathlib import Path
import altair as alt
import pandas as pd
import streamlit as st
from reportlab.pdfgen import canvas

assets = Path(__file__).parent / "assets"


def atlas(t):
    st.subheader("Where are your strongest matches?")
    st.caption(
        "The map follows the filters in County rankings. Each dot marks a Census reference point. Hover or tap for details. Blank areas have no visible matches."
    )
    if t.empty:
        st.info("Relax the ranking filters to see counties.")
        return
    metric = st.radio(
        "Color dots by",
        ["Fit / 100", "Rent ($/month)", "Unemployment (%)"],
        horizontal=True,
    )
    count = st.selectbox("Show on map", ["All matches", "Top 100", "Top 25"])
    data = (
        t.head({"All matches": len(t), "Top 100": 100, "Top 25": 25}[count])
        .rename_axis("County")
        .reset_index()
        .rename(columns={"rent": "Rent ($/month)", "unemployment": "Unemployment (%)"})
    )
    data = data[
        [
            "County",
            "Rank",
            "Fit / 100",
            "Rent ($/month)",
            "Unemployment (%)",
            "INTPTLONG",
            "INTPTLAT",
        ]
    ].iloc[::-1]
    st.caption(
        f"{len(data):,} counties shown. Turquoise dots indicate {'higher fit' if metric=='Fit / 100' else 'lower '+metric.split()[0].lower()}. Nearby dots can overlap."
    )
    base = alt.Chart(
        alt.InlineData(
            values=json.loads((assets / "states.json").read_text()),
            format=alt.TopoDataFormat(type="topojson", feature="states"),
        )
    ).mark_geoshape(fill="#24213e", stroke="#736a98", strokeWidth=0.6)
    colors = ["#875fc7", "#ff77aa", "#ffda85", "#64fff1"]
    if metric != "Fit / 100":
        colors.reverse()
    dots = (
        alt.Chart(data)
        .mark_circle(
            size=60 if len(data) < 110 else 22,
            opacity=0.94,
            stroke="#101128",
            strokeWidth=0.45,
        )
        .encode(
            longitude="INTPTLONG:Q",
            latitude="INTPTLAT:Q",
            color=alt.Color(
                metric + ":Q",
                scale=alt.Scale(range=colors, zero=False),
                legend=alt.Legend(
                    orient="bottom",
                    gradientLength=200,
                    labelColor="#fff6ee",
                    titleColor="#fff6ee",
                ),
            ),
            tooltip=[
                "County:N",
                "Rank:Q",
                alt.Tooltip("Fit / 100:Q", format=".2f"),
                alt.Tooltip("Rent ($/month):Q", format="$,.0f"),
                "Unemployment (%):Q",
            ],
        )
    )
    st.altair_chart(
        (base + dots).project(type="albersUsa").properties(height=390),
        width="stretch",
        theme=None,
    )
    st.caption(
        "Alaska and Hawaii appear as insets. State outlines come from US Atlas. County points come from the 2025 Census Gazetteer."
    )
    with st.expander("Read the map as a table"):
        st.dataframe(data.iloc[::-1, :5].round(2), hide_index=True)


def redistribute(w, k, share):
    rest = w.copy()
    rest[k] = 0
    if rest.sum() == 0:
        rest[:] = 1.0
        rest[k] = 0
    result = rest / rest.sum() * (1 - share)
    result[k] = share
    return result


def scenario(d, p, w, pair, labels):
    st.subheader("Would your choice change?")
    st.caption(
        "Pick two counties in Compare. Change one priority here to see whether the winner flips. Your main rankings stay unchanged."
    )
    k = st.selectbox("Priority to test", list(labels), format_func=labels.get)
    pct = st.slider("Trial weight (%)", 0, 100, 50)
    trial = redistribute(w, k, pct / 100)
    score = p.mul(trial).sum(axis=1).round(10)
    ranks = score.rank(method="min", ascending=False).astype(int)
    st.write(
        f"Moving {labels[k]} from {w[k]:.1%} to {pct}% gives these results across all {len(d):,} counties."
    )
    for col, name in zip(st.columns(2), pair):
        col.write(name)
        col.metric(
            "Trial fit / 100",
            f"{score[name]:.2f}",
            f"{score[name]-d.at[name,'Fit / 100']:+.2f} points",
            delta_color="off",
        )
        col.caption(
            f"National rank moves from {d.at[name,'Rank']:,} to {ranks[name]:,}."
        )
    ends = [p.loc[pair].mul(redistribute(w, k, v)).sum(axis=1) for v in (0, 1)]
    a, b = [s.iloc[0] - s.iloc[1] for s in ends]
    if a * b < 0:
        cut = 100 * a / (a - b)
        st.success(
            f"The lead changes at about {cut:.1f}%. Below that weight, {pair[int(a<0)]} leads. Above it, {pair[int(b<0)]} leads."
        )
    elif abs(a) + abs(b) < 1e-10:
        st.info("These counties tie across the entire range.")
    else:
        st.info(
            "Changing this weight alone never reverses the order. The counties may tie at an endpoint."
        )
    rows = [
        dict(
            Weight=i,
            County=name,
            Fit=(1 - i / 100) * ends[0][name] + i / 100 * ends[1][name],
        )
        for name in pair
        for i in range(101)
    ]
    chart = (
        alt.Chart(pd.DataFrame(rows))
        .mark_line(strokeWidth=3)
        .encode(
            x=alt.X("Weight:Q", title="Trial weight (%)"),
            y=alt.Y("Fit:Q", title="Fit / 100", scale=alt.Scale(domain=[0, 100])),
            color=alt.Color("County:N", legend=alt.Legend(orient="bottom", columns=1)),
            tooltip=["County", "Weight", alt.Tooltip("Fit:Q", format=".2f")],
        )
    )
    marker = (
        alt.Chart(pd.DataFrame({"Weight": [pct]}))
        .mark_rule(color="#ffda85", strokeDash=[4, 3])
        .encode(x="Weight:Q")
    )
    st.altair_chart(chart + marker, width="stretch")
    st.caption(
        "The dashed line marks your trial. Other weights keep their relative proportions. If all others were zero, they split the remainder equally."
    )
    st.table(
        pd.DataFrame({"Current (%)": 100 * w, "Trial (%)": 100 * trial})
        .rename(index=labels)
        .round(2)
    )
    st.subheader("National top five under these weights")
    st.table(
        pd.DataFrame(
            {"Trial rank": ranks, "Original rank": d.Rank, "Trial fit / 100": score}
        )
        .sort_index()
        .sort_values("Trial rank", kind="stable")
        .head()
        .round(2)
    )


def report(rows, w, salary, target):
    out = BytesIO()
    c = canvas.Canvas(out, pagesize=(612, 792))
    c.setTitle("First Move | My county shortlist")

    def txt(x, y, s, size=11, color="#171832", bold=False):
        c.setFillColor(color)
        c.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        c.drawString(x, y, str(s))

    c.setFillColor("#16132e")
    c.rect(0, 680, 612, 112, fill=1, stroke=0)
    txt(34, 752, "FIRST MOVE    /    MIAMI BEACH", 11, "#64fff1", True)
    txt(34, 709, "My county shortlist", 29, "#ff92b4", True)
    txt(
        34,
        648,
        f"Gross salary   ${salary:,}/year     |     Rent target   {target}%     |     Monthly rent budget   ${salary*target/1200:,.0f}",
        12,
    )
    txt(
        34,
        621,
        "Weights   "
        + "    ".join(
            f"{name} {w[k]:.1%}"
            for k, name in zip(
                ["rent", "unemployment", "finance", "income"],
                ["Rent", "Unemployment", "Finance", "Income"],
            )
        ),
        10,
    )
    for i, (name, r) in enumerate(rows.iterrows()):
        y = 579 - i * 80
        c.setFillColor("#f0f5f7")
        c.rect(27, y - 53, 558, 71, stroke=0, fill=1)
        txt(36, y, name, 13, bold=True)
        txt(
            392,
            y,
            f"#{int(r.Rank)}    |    Fit {r['Fit / 100']:.2f} / 100",
            12,
            "#006766",
            True,
        )
        txt(
            36,
            y - 20,
            f"Rent ${r.rent:,.2f}/mo    |    {1200*r.rent/salary:.1f}% of gross pay    |    Budget minus rent ${salary*target/1200-r.rent:,.2f}/mo",
        )
        txt(
            36,
            y - 38,
            f"Unemployment {r.unemployment:.1f}%    |    Household income ${r.income:,.0f}/yr    |    Finance sites {r.finance:.2f} per 10,000",
        )
    txt(34, 128, "Reading the numbers", 12, bold=True)
    for i, line in enumerate(
        [
            "National rank uses your main weights across 1,358 eligible counties. Higher fit is better.",
            "Rent is Zillow, September 2026. USDA ERS supplies 2023 unemployment and 2022 median household income.",
            "Finance and insurance sites use Census County Business Patterns 2023 and Census 2024 population.",
            "The budget excludes taxes and other expenses. Check current listings and job offers before deciding.",
        ]
    ):
        txt(34, 106 - 15 * i, line, 9)
    c.save()
    return out.getvalue()


def shortlist(d, w, salary, target, pair):
    st.subheader("Take your favorites with you")
    st.caption(
        "Choose up to five counties from the full ranking. Selections last for this session. Download a copy before leaving."
    )
    names = st.multiselect(
        "My counties", sorted(d.index), max_selections=5, key="favorites"
    )
    st.button(
        "Use the two counties in Compare",
        on_click=lambda: st.session_state.update(favorites=list(pair)),
    )
    if not names:
        st.info("Choose counties above or bring over your comparison.")
        return
    rows = d.loc[names].sort_values("Rank")
    st.caption(
        f"Using ${salary:,}/year and a {target}% rent target from Paycheck planner. Positive budget room means rent is below your target."
    )
    view = rows[
        ["Rank", "Fit / 100", "rent", "unemployment", "finance", "income"]
    ].rename(
        columns={
            "rent": "Rent ($/mo)",
            "unemployment": "Unemployment (%)",
            "finance": "Finance sites per 10,000",
            "income": "Household income ($/yr)",
        }
    )
    view.insert(3, "Budget room ($/mo)", salary * target / 1200 - rows.rent)
    st.dataframe(view.round(2), width="stretch")
    st.download_button(
        "Download my one-page PDF",
        report(rows, w, salary, target),
        "First_Move_Shortlist.pdf",
        "application/pdf",
        type="primary",
    )
    st.download_button("Download shortlist as CSV", view.to_csv(), "shortlist.csv")
