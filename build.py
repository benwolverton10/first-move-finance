"""Recreate the class county table, then enrich it with Census sector 52."""

from pathlib import Path
import hashlib, urllib.request
import pandas as pd

root = Path(__file__).resolve().parent
raw = root / "data_raw"
raw.mkdir(exist_ok=True)
out = root / "data_clean"
out.mkdir(exist_ok=True)
manifest = []
for url in (root / "sources.txt").read_text().splitlines():
    f = raw / url.split("/")[-1]
    if not f.exists():
        with urllib.request.urlopen(url, timeout=150) as response:
            f.write_bytes(response.read())
    manifest.append(
        dict(
            file=f.name,
            url=url,
            bytes=f.stat().st_size,
            sha256=hashlib.sha256(f.read_bytes()).hexdigest(),
        )
    )
pd.DataFrame(manifest).to_csv(out / "sources.csv", index=False)
audit = []
miss = []


def key(x, a, b):
    x["GEOID"] = x[a].str.strip().str.zfill(2) + x[b].str.strip().str.zfill(3)
    assert x.GEOID.str.fullmatch("[0-9]{5}").all()
    return x


def join(name, y, k="GEOID"):
    global x
    assert y[k].notna().all() and y[k].is_unique
    cols = y.columns.drop(k)
    assert not set(cols).intersection(x.columns)
    unmatched = y[~y[k].isin(x[k])]
    miss.extend(dict(source=name, code=c) for c in unmatched[k])
    x = x.merge(
        y,
        on=k,
        how="left",
        validate="many_to_one" if k == "STATE" else "one_to_one",
        indicator=True,
    )
    hit = x.pop("_merge").eq("both").sum()
    assert len(x) == 3222 and x.GEOID.is_unique
    for col in cols:
        audit.append(
            dict(
                source=name,
                source_keys=len(y),
                matched=hit,
                unmatched_counties=len(x) - hit,
                unused_source_keys=len(unmatched),
                field=col,
                values=x[col].count(),
                Benton_AR=x.loc[x.GEOID == "05007", col].item(),
            )
        )
    print(name, hit, x[cols].count().tolist())


points = pd.read_csv(
    raw / "2025_Gaz_counties_national.zip",
    sep="|",
    dtype={"GEOID": str},
    usecols=["GEOID", "INTPTLAT", "INTPTLONG"],
).rename(columns={"GEOID": "fips"})
assert points.fips.is_unique and not points.isna().any().any()
points.to_csv(out / "points.csv", index=False)
x = pd.read_csv(
    raw / "2025_Gaz_counties_national.zip",
    sep="|",
    dtype=str,
    usecols=["GEOID", "USPS", "NAME"],
)
assert x.GEOID.str.fullmatch("[0-9]{5}").all()
p = pd.read_csv(
    raw / "co-est2024-alldata.csv",
    encoding="latin1",
    dtype={"STATE": str, "COUNTY": str, "SUMLEV": str},
)
join(
    "Population",
    key(p[p.SUMLEV == "050"].copy(), "STATE", "COUNTY")[
        [
            "GEOID",
            "POPESTIMATE2024",
            "NPOPCHG2024",
            "BIRTHS2024",
            "DEATHS2024",
            "DOMESTICMIG2024",
            "INTERNATIONALMIG2024",
        ]
    ],
)
u = pd.read_excel(
    raw / "ers_unemployment_income_2023.xlsx", header=4, dtype={"FIPS_Code": str}
).rename(columns={"FIPS_Code": "GEOID"})
u.GEOID = u.GEOID.str.zfill(5)
inc = "Median_Household_Income_2022"
rate = "Unemployment_rate_2023"
u[rate] = pd.to_numeric(u[rate], errors="coerce").round(1)
join(
    "USDA",
    u.loc[
        ~u.GEOID.str.endswith("000"),
        ["GEOID", "Metro_2023", "Civilian_labor_force_2023", rate, inc],
    ].apply(lambda s: s if s.name == "GEOID" else pd.to_numeric(s, errors="coerce")),
)
z = pd.read_csv(
    raw / "zillow_zori_county.csv",
    dtype={"StateCodeFIPS": str, "MunicipalCodeFIPS": str},
)
key(z, "StateCodeFIPS", "MunicipalCodeFIPS")
join(
    "Zillow",
    z[["GEOID", "RegionName", "2026-09-30"]].rename(
        columns={"2026-09-30": "rent_2026_09"}
    ),
)
f = pd.read_csv(raw / "fema_disaster_declarations.csv", dtype=str)
key(f, "fipsStateCode", "fipsCountyCode")
f = f[~f.GEOID.str.endswith("000")]
join(
    "FEMA",
    f.groupby("GEOID", as_index=False).agg(
        declaration_rows=("disasterNumber", "size"),
        distinct_disasters=("disasterNumber", "nunique"),
        latest_declaration=("declarationDate", "max"),
    ),
)
for c in ["declaration_rows", "distinct_disasters"]:
    x[c] = x[c].fillna(0).astype(int)
m = pd.read_excel(raw / "list1_2023.xlsx", header=2, dtype=str).dropna(
    subset=["FIPS County Code"]
)
join(
    "Metro",
    key(m, "FIPS State Code", "FIPS County Code")[
        [
            "GEOID",
            "CBSA Title",
            "Metropolitan/Micropolitan Statistical Area",
            "Central/Outlying County",
        ]
    ],
)
x["STATE"] = x.GEOID.str[:2]
join(
    "State population",
    p.loc[p.SUMLEV == "040", ["STATE", "POPESTIMATE2024"]].rename(
        columns={"POPESTIMATE2024": "state_population"}
    ),
    "STATE",
)
x["county_share_of_state"] = 100 * x.POPESTIMATE2024 / x.state_population
x["rent_share"] = 1200 * x.rent_2026_09 / x[inc]
x["net_domestic_per_1000"] = 1000 * x.DOMESTICMIG2024 / x.POPESTIMATE2024
x["week11_screen"] = (
    (x[inc] >= 60000)
    & (x.rent_2026_09 <= 1400)
    & (x[rate] <= 4)
    & (x.DOMESTICMIG2024 > 0)
)
x.to_csv(out / "county_table.csv", index=False)
b = pd.read_csv(
    raw / "cbp23co.zip", dtype=str, usecols=["fipstate", "fipscty", "naics", "est"]
)
b = key(b[b.naics == "52----"].copy(), "fipstate", "fipscty")
b["finance_sites"] = pd.to_numeric(b.est)
join("New · Census CBP", b[["GEOID", "finance_sites"]])
x["finance"] = 10000 * x.finance_sites / x.POPESTIMATE2024
x["place"] = x.NAME + ", " + x.USPS
x = x.rename(
    columns={
        "GEOID": "fips",
        inc: "income",
        rate: "unemployment",
        "rent_2026_09": "rent",
    }
)
cols = ["rent", "income", "unemployment", "finance"]
x["eligible"] = x[cols].notna().all(axis=1)
x["missing_factors"] = x[cols].isna().apply(lambda s: ", ".join(s.index[s]), axis=1)
x.to_csv(root / "counties.csv", index=False)
z.loc[z.GEOID.isin(x.fips), ["GEOID", *z.filter(regex=r"^20[0-9]{2}-").columns]].to_csv(
    out / "rent_history.csv", index=False
)
a = pd.DataFrame(audit)
a.to_csv(out / "join_checks.csv", index=False)
pd.DataFrame(miss).to_csv(out / "unused_keys.csv", index=False)
print(a[["field", "Benton_AR"]].to_string(index=False))
print(
    x[cols].count(),
    x.eligible.sum(),
    x.week11_screen.sum(),
    x.rent_share.median(),
    x.rent.corr(x.income),
)
assert x.POPESTIMATE2024.sum() == 340110988
assert x.rent.count() == 1358 and x.week11_screen.sum() == 149
assert (
    round(x.rent_share.median(), 1) == 26.3 and round(x.rent.corr(x.income), 2) == 0.61
)
assert (
    (x.groupby("STATE").county_share_of_state.sum().drop("72") - 100).abs() < 1e-7
).all()
t = x.set_index("fips").loc["05007"]
assert (
    round(t.rent),
    t.income,
    t.unemployment,
    t.POPESTIMATE2024,
    t.finance_sites,
) == (1607, 86374, 2.4, 321566, 406)
assert x.place.is_unique and x.fips.is_unique
with pd.ExcelWriter(out / "county_table.xlsx", engine="openpyxl") as writer:
    for sheet, df in [
        ("All counties", x),
        ("Eligible", x[x.eligible]),
        ("Week 11 screen", x[x.week11_screen].sort_values("rent_share")),
        ("Join checks", a),
        ("Sources", pd.DataFrame(manifest)),
    ]:
        df.to_excel(writer, index=False, sheet_name=sheet)
        ws = writer.sheets[sheet]
        ws.freeze_panes = "B2"
        ws.auto_filter.ref = ws.dimensions
        from openpyxl.utils import get_column_letter
        from openpyxl.styles import PatternFill, Font

        for i, c in enumerate(df.columns, 1):
            ws.column_dimensions[get_column_letter(i)].width = min(
                65, max(14, len(c) + 4, df[c].astype(str).str.len().max() + 1)
            )
            cell = ws.cell(1, i)
            cell.fill = PatternFill("solid", fgColor="20203F")
            cell.font = Font(color="60ECE1", bold=True)
            if df[c].dtype.kind == "f":
                for row in range(2, len(df) + 2):
                    ws.cell(row, i).number_format = "#,##0.00"
