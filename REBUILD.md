# County data reconstruction • December 10, 2026

This rebuild covers the inputs needed for the capstone. It is not a recovery of the original student files. The two copies of Week 8 Collect were identical. No instructor demo code, data or artwork was used.

## Week 8 • Collect and inspect

Start with the 2025 Census national county gazetteer. Keep its 3,222 unique five-character GEOIDs, state abbreviations and names. These include 78 Puerto Rico municipalities. Use the fixed October 26 course snapshots for Zillow and FEMA as Week 10 requests. The live feeds can change. The historical mortgage series, new home sales and other inspection exercises are unnecessary for this ranking.

## Week 9 • Cleaning

Read codes as strings, retain leading zeros, count missing values and keep raw inputs separate. The HMDA exercise covers Northwest Arkansas loans. It cannot supply nationwide county comparisons, so it stays separate. Round USDA unemployment to the reported tenth of a percentage point to remove floating-point noise before scoring ties.

## Week 10 • Combining

Every left join preserves all 3,222 gazetteer rows. Use a unique five-digit Census code on each side, except for the final state totals join, where many counties share a two-digit state code. No NOAA codes are involved. The original USDA link returned 404. The course repository's archived ERS workbook matches the lab benchmarks.

| Input | Matched rows | Benton County, Arkansas (05007) |
|---|---:|---|
| Census 2024 population estimates, county rows | 3,144 | 321,566 residents and +5,720 net domestic migrants |
| USDA ERS workbook, county rows | 3,221 | 2022 median income $86,374 and 2023 unemployment 2.4% |
| Zillow, September 2026 | 1,358 | $1,607.48/month |
| FEMA, grouped by county | 3,210 | 8 rows and 8 distinct disasters |
| Census 2023 metro crosswalk | 1,915 | Fayetteville–Springdale–Rogers, central county |
| Census 2024 state totals | 3,144 | 10.41% of Arkansas |
| Additional Census 2023 business data | 3,022 | 406 finance and insurance locations |

Population sums to 340,110,988. All state shares sum to 100% within rounding where state totals exist. USDA matched records include blanks. Income is present for 3,143 counties and unemployment for 3,212. Historical boundaries were never joined by name. In particular, the eight former Connecticut counties in Zillow cannot be assigned directly to the nine planning regions.

FEMA starts with 26,199 records. Remove 913 statewide or unassigned 000 codes. Aggregate the remaining 25,286 rows into 3,238 keys before joining. Per the lab, unmatched counts become zero and dates stay blank. Boundary changes make zero ambiguous. No disaster counts enter the score. A blank metro designation means outside a listed area. See join_checks.csv for field-level counts before filling FEMA zeros.

## Week 11 • Summarize

Annualized rent divided by 2022 median household income gives a median ratio of 26.3% across covered counties. Benton County, AR is 22.33%. These use different years and do not measure any individual's rent burden. The prescribed screen returns 149 counties. Benton County, Iowa has the lowest ratio among them. Lonoke, Craighead and Faulkner pass in Arkansas.

## Week 12 • Visualize and cross-check

Monthly rent histories run from January 2015 through September 2026. Tests compare the final month with every ranked county. The Arkansas median rounds to $1,178 and Texas to $1,449. The county-level rent and income correlation rounds to 0.61. Each county counts once. Missing rents are never set to zero.

## Capstone addition

The original county table has no Census County Business Patterns data. Join its 2023 county file using the single sector 52 total (52----). Do not add subsectors again. Fifty unmatched codes end in 999. Missing sector rows remain blank. Divide establishments by 2024 population and multiply by 10,000. Benton County has 12.63 per 10,000. Different reference years are a limitation. A branch and a large office each count once. The measure describes local industry presence and cannot predict vacancies or wages.

Lower rent and unemployment score better. Higher median household income and finance density score better. Every distinct value receives an equally spaced position from 0 to 100. This ignores absolute gaps and the number of counties tied at each value. The app takes a weighted mean with the visitor's slider values. A constant factor would score 50. The same 1,358 complete counties are used for every preference profile. All 1,864 excluded rows lack Zillow rent. Coverage represents 90.8% of the population in the state and DC estimates, with larger rental markets more likely to be represented.

## Map and sensitivity analysis

The map joins 2025 Gazetteer coordinates by five-character county code, retaining all 3,222 rows. All 1,358 ranked counties have both coordinates. The state outlines are for orientation. No coordinates enter the scores.

For the trial slider, give the chosen factor weight t and distribute 1 − t across the others in their existing proportions. If the others originally had zero total weight, divide equally. Each county's trial score is a straight line between its scores at t = 0 and t = 1. If the difference between counties A and B is a at zero and b at one, a sign change means they tie at t = a / (a − b). The app reranks all eligible counties for each trial. The PDF and CSV shortlist use the main ranking.
