from extras import atlas, scenario, shortlist
import altair as alt
from coast import masthead
from pathlib import Path
import pandas as pd
import streamlit as st

st.set_page_config(page_title="First Move | County explorer", layout="wide")
path = Path(__file__).with_name("counties.csv")
labels = {
    "rent": "Rent ($/month)",
    "unemployment": "Unemployment (%)",
    "finance": "Finance & insurance sites per 10,000 residents",
    "income": "Median household income ($/year)",
}
short = {
    "rent": "Rent",
    "unemployment": "Unemployment",
    "finance": "Finance sites",
    "income": "Income",
}
raw = pd.read_csv(path, dtype={"fips": str, "STATE": str})


raw = raw.merge(
    pd.read_csv(path.parent / "data_clean" / "points.csv", dtype={"fips": str}),
    on="fips",
    validate="one_to_one",
    how="left",
)


@st.cache_data
def history():
    return pd.read_csv(
        path.parent / "data_clean" / "rent_history.csv", dtype={"GEOID": str}
    ).set_index("GEOID")


d = raw.dropna(subset=["place", "fips", *labels]).set_index("place")
if len(d) < 2 or not d.index.is_unique:
    st.error("Check coverage and duplicate county names.")
    st.stop()
st.markdown(masthead(), unsafe_allow_html=True)
with st.sidebar:
    st.markdown(
        '<div class="dial">FM  86.0 &nbsp; / &nbsp; MIAMI</div>', unsafe_allow_html=True
    )
    st.header("Your priorities")
    presets = {
        "Balanced": [3, 3, 3, 3],
        "Save on rent": [5, 2, 1, 1],
        "Career first": [2, 5, 1, 3],
        "Finance network": [2, 2, 5, 1],
    }
    profile = st.selectbox("Starting point", list(presets))
    with st.form("priorities"):
        st.caption("0 ignores a factor. 5 gives it the most influence.")
        w = pd.Series(
            {
                k: st.slider(labels[k], 0, 5, v, key=profile + k)
                for k, v in zip(labels, presets[profile])
            }
        )
        st.form_submit_button("Update matches", type="primary")
    if not w.sum():
        st.warning("Choose at least one positive weight.")
        st.stop()
    w = w / w.sum()
    st.subheader("Applied weights")
    for k, v in w.items():
        st.write(f"{labels[k]} · {v:.2%}")
    st.divider()
    st.markdown('<div class="dial">OCEAN DRIVE FM</div>', unsafe_allow_html=True)
    st.caption("Play the original synth track while you explore.")
    st.audio(
        str(path.parent / "assets" / "ocean-drive.mp3"), format="audio/mpeg", loop=True
    )
p = pd.DataFrame(index=d.index)
for k in labels:
    r = d[k].rank(method="dense", ascending=k not in ("rent", "unemployment"))
    p[k] = 100 * (r - 1) / (r.max() - 1) if r.max() > 1 else 50
d["Fit / 100"] = p.mul(w).sum(axis=1).round(10)
d = d.sort_index().sort_values("Fit / 100", ascending=False, kind="stable")
d.insert(0, "Rank", d["Fit / 100"].rank(method="min", ascending=False).astype(int))
st.caption(
    f"{len(d):,} eligible counties · Adjust priorities in the sidebar. On mobile, open the sidebar at the top left."
)
rank, map_tab, compare, trial_tab, budget, saved, how = st.tabs(
    [
        "County rankings",
        "Map",
        "Compare",
        "What if?",
        "Paycheck planner",
        "Shortlist",
        "How this works",
    ]
)
with rank:
    a, b = st.columns(2)
    states = d.index.str.rsplit(", ", n=1).str[-1]
    selected = a.multiselect("States to include", sorted(set(states)))
    cap = b.number_input("Maximum monthly rent ($, 0 for any)", 0, step=50)
    t = d[
        (states.isin(selected) if selected else True)
        & (d.rent <= cap if cap else d.rent.notna())
    ]
    if st.checkbox(
        "Apply the Week 11 affordability screen",
        help="Income ≥ $60,000, rent ≤ $1,400, unemployment ≤ 4%, positive net domestic migration in 2024.",
    ):
        t = t[t.week11_screen]
    if t.empty:
        st.info("Relax the rent limit, state selection or affordability screen.")
    else:
        first = t.index[0]
        st.markdown('<div class="dial">TOP MATCH</div>', unsafe_allow_html=True)
        st.subheader(first)
        a, b, c = st.columns(3)
        a.metric("Best visible fit", f"{t.iloc[0]['Fit / 100']:.1f} / 100")
        b.metric("Monthly rent", f"${t.iloc[0].rent:,.0f}")
        c.metric("Matching filters", f"{len(t):,}")
        st.caption(
            "Largest contribution to this match · "
            + labels[(p.loc[first] * w).idxmax()]
        )
        view = (
            t[["Rank", "Fit / 100", *labels, "fips"]]
            .rename(columns={**labels, "fips": "County FIPS"})
            .rename_axis("County")
        )
        st.caption(
            "Top 25 matching counties by national rank. Rent is from September 2026. See How this works for all dates."
        )
        st.dataframe(view.head(25).round(2), width="stretch")
        st.download_button(
            "Download all filtered results", view.to_csv(), "matches.csv"
        )
        st.subheader("What drives the leading scores?")
        st.caption("Each segment adds weighted points to the total fit score (0–100).")
        top = (
            p.loc[t.head(8).index]
            .mul(w)
            .rename(columns=short)
            .rename_axis("County")
            .reset_index()
            .melt("County", var_name="Factor", value_name="Points")
        )
        chart = (
            alt.Chart(top)
            .mark_bar()
            .encode(
                y=alt.Y(
                    "County:N",
                    sort=list(t.head(8).index),
                    axis=alt.Axis(labelLimit=160),
                ),
                x=alt.X(
                    "Points:Q",
                    stack="zero",
                    title="Weighted fit points",
                    scale=alt.Scale(domain=[0, 100]),
                ),
                color=alt.Color(
                    "Factor:N", legend=alt.Legend(orient="bottom", columns=2)
                ),
                tooltip=["County", "Factor", alt.Tooltip("Points:Q", format=".2f")],
            )
        )
        st.altair_chart(chart, width="stretch")
        with st.expander("Look up any eligible county"):
            lookup = st.selectbox(
                "County to look up",
                sorted(d.index),
                index=(
                    sorted(d.index).index("Benton County, AR")
                    if "Benton County, AR" in d.index
                    else 0
                ),
            )
            st.write(
                f"National rank {d.at[lookup,'Rank']:,} of {len(d):,} · Fit {d.at[lookup,'Fit / 100']:.2f} / 100"
            )
            st.table(
                pd.DataFrame(
                    {
                        "Factor value": d.loc[lookup, list(labels)].astype(float),
                        "Score / 100": p.loc[lookup],
                        "Weight (%)": 100 * w,
                        "Fit points": p.loc[lookup] * w,
                    }
                )
                .rename(index=labels)
                .round(2)
            )
with map_tab:
    atlas(t)
with compare:
    a, b = st.columns(2)
    left = a.selectbox("First county", d.index)
    right = b.selectbox("Second county", d.index.drop(left))
    pair = [left, right]
    gap = (p.loc[left] - p.loc[right]) * w
    diff = gap.sum()
    if abs(diff) < 1e-10:
        st.info("These counties tie under your current weights.")
    else:
        winner, other = (left, right) if diff > 0 else (right, left)
        edge = gap if diff > 0 else -gap
        st.info(
            f"{winner} leads by {abs(diff):.2f} fit points. Its biggest advantage over {other} is {short[edge.idxmax()].lower()}, worth {edge.max():.2f} points of the difference. Try What if? to test other priorities."
        )
    st.table(
        d.loc[pair, ["Rank", "Fit / 100", *labels]]
        .rename(columns=labels)
        .T.style.format("{:,.2f}")
    )
    st.subheader("Factor scores before weighting")
    st.caption("Higher is better on every axis, including rent and unemployment.")
    scores = (
        p.loc[pair]
        .rename(columns=short)
        .rename_axis("County")
        .reset_index()
        .melt("County", var_name="Factor", value_name="Score")
    )
    chart = (
        alt.Chart(scores)
        .mark_bar()
        .encode(
            y=alt.Y("Factor:N", axis=alt.Axis(labelLimit=120)),
            yOffset="County:N",
            x=alt.X(
                "Score:Q",
                title="Factor score (0–100)",
                scale=alt.Scale(domain=[0, 100]),
            ),
            color=alt.Color("County:N", legend=alt.Legend(orient="bottom", columns=1)),
            tooltip=["County", "Factor", alt.Tooltip("Score:Q", format=".2f")],
        )
        .properties(height=230)
    )
    st.altair_chart(chart, width="stretch")
    st.caption("Contribution by factor in fit points")
    st.table(p.loc[pair].mul(w).rename(columns=labels).T.round(2))
    st.subheader("How rents have changed")
    h = history().loc[d.loc[pair, "fips"]].T
    h.columns = pair
    h.index = pd.to_datetime(h.index)
    long = (
        h.rename_axis("Month")
        .reset_index()
        .melt("Month", var_name="County", value_name="Rent")
    )
    chart = (
        alt.Chart(long)
        .mark_line(invalid="break-paths-show-domains", strokeWidth=3)
        .encode(
            x=alt.X("Month:T", title="Month"),
            y=alt.Y(
                "Rent:Q", title="Typical monthly rent ($)", scale=alt.Scale(zero=True)
            ),
            color=alt.Color("County:N", legend=alt.Legend(orient="bottom", columns=1)),
            tooltip=[
                "County",
                alt.Tooltip("Month:T", format="%b %Y"),
                alt.Tooltip("Rent:Q", format="$,.0f"),
            ],
        )
    )
    st.altair_chart(chart, width="stretch")
    st.caption(
        "Zillow Observed Rent Index, January 2015 through September 2026. Gaps indicate unavailable months. Dollar amounts are not adjusted for inflation."
    )
    st.subheader("What the local numbers mean")
    for col, name in zip(st.columns(2), pair):
        row = d.loc[name]
        col.write(name)
        col.write(
            f"{int(row.finance_sites):,} finance and insurance sites in 2023. Population in 2024 was {int(row.POPESTIMATE2024):,}."
        )
        col.write(
            f"Annualized rent equals {row.rent_share:.1f}% of 2022 median household income."
        )
with budget:
    st.subheader("Test a job offer")
    salary = st.number_input("Gross annual salary ($)", 1000, value=65000, step=1000)
    target = st.slider("Your rent budget (% of gross income)", 5, 60, 30)
    st.write(
        f"Your monthly rent budget is ${salary*target/1200:,.0f}. Change counties in Compare."
    )
    for col, name in zip(st.columns(2), pair):
        rent = d.at[name, "rent"]
        col.subheader(name)
        col.metric("Gross pay spent on rent", f"{1200*rent/salary:.1f}%")
        col.metric("Monthly budget minus rent", f"${salary*target/1200-rent:,.0f}")
        col.write(
            f"Annual salary needed at your target share · ${1200*rent/target:,.0f}"
        )
    st.caption(
        "Illustration only. Excludes taxes, utilities, benefits and other expenses. These inputs do not change rankings."
    )
with trial_tab:
    scenario(d, p, w, pair, labels)
with saved:
    shortlist(d, w, salary, target, pair)
with how:
    st.header("How this works")
    st.markdown(
        """The starting table follows FINN 43203 Weeks 8–11. It includes counties and county equivalents, including Puerto Rico, from the **2025 Census Gazetteer**. All joins use Census codes. Unmatched historical boundaries stay unmatched.

| Factor | Better | Source and date |
|---|---|---|
| Typical monthly rent | Lower | Zillow Observed Rent Index, September 2026 |
| Unemployment rate | Lower | BLS annual rate, 2023, distributed by USDA Economic Research Service |
| Median annual household income | Higher | Census income estimates, 2022, distributed by USDA Economic Research Service |
| Finance and insurance locations per 10,000 residents | Higher | Census County Business Patterns, 2023, divided by Census Vintage 2024 population and multiplied by 10,000 |

**New source.** County Business Patterns supplies the number of establishments with paid employees in NAICS sector 52. Only the sector total is counted. A missing record stays blank. For example, Benton County, AR (05007) has 406 sites and 321,566 residents, or 12.63 sites per 10,000.

**Coverage.** The 1,358 ranked counties account for 90.8% of the population in the 2024 estimates for the states and DC. All 1,864 exclusions lack rent. Smaller rental markets are underrepresented. Some historical Connecticut codes cannot be matched to the newer planning regions.

**Optional Week 11 screen.** This keeps counties with income of at least $60,000, rent of at most $1,400, unemployment of at most 4%, and positive net domestic migration in the Census 2024 estimates. The comparison and paycheck planner use the full eligible list.

**Scoring**"""
    )
    st.write(
        f"Counties join by five-digit Census FIPS code. Of {len(raw):,} input rows, {len(raw)-len(d):,} lack a matched name, code or factor and are excluded even if the missing factor has zero weight."
    )
    st.write(
        "Each distinct value gets a position from worst to best. Ties share a position. Score = 100 × (position − 1) / (number of distinct values − 1). A constant factor gets 50. This measures order and ignores the size of gaps."
    )
    st.write(
        "Each slider divided by the sum of all sliders gives its weight. Multiply each factor score by its weight and add the results. For example, weights of 75% and 25% on scores of 80 and 40 give 70. We remove floating-point noise at ten decimals, then rank before display rounding. Equal totals share rank and appear alphabetically. Filters preserve the full comparison group."
    )
    st.write(
        "Different years and changing county boundaries limit comparisons. Missing rent data can skew coverage. Unemployment covers all sectors. Site density treats small and large offices equally and cannot measure vacancies or starting salaries. Household income includes multiple earners and is a weak guide to starting pay. The rent share compares different years and populations. It is a rough ratio, not the typical renter’s actual burden. County averages can hide neighborhood differences."
    )
    st.subheader("Map, scenarios and shortlist")
    st.write(
        "The map uses 2025 Census internal points and US Atlas state outlines. Each dot represents one eligible county. A point is an approximate location for the whole county."
    )
    st.write(
        "What if? recalculates every national score as you vary one weight. The crossing is where the two weighted sums are equal. The shortlist uses the main weights and the paycheck planner budget. Budget room equals annual gross pay times the target fraction divided by 12, minus monthly rent."
    )
    with st.expander("See source files and join checks"):
        links = pd.read_csv(path.parent / "data_clean" / "sources.csv")
        for row in links.itertuples():
            st.markdown(f"- [{row.file}]({row.url})")
        st.dataframe(
            pd.read_csv(path.parent / "data_clean" / "join_checks.csv"), hide_index=True
        )
        st.caption(
            "Values count nonblank records immediately after each join. Unmatched FEMA counts subsequently become zero."
        )
    st.download_button(
        "Download excluded rows",
        raw[~raw.place.isin(d.index)].to_csv(index=False),
        "excluded.csv",
    )
st.caption("Ben Wolverton   /   FINN 43203   /   Sam M. Walton College of Business")
