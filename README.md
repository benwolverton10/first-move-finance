# First Move

A Miami Beach–themed county finder for finance graduates. Built for FINN 43203 at the University of Arkansas. The ranking covers 1,358 counties and county equivalents across 49 states and DC. The visual theme does not favor Florida.

## Run locally

Extract the entire project and open a terminal in the folder containing app.py. Keep the .streamlit directory for the theme. Python 3.12 was used for testing.

```sh
python -m pip install -r requirements.txt
python check.py
python -m streamlit run app.py
```

Choose a preset or change the sliders and click **Update matches**. The state, rent and Week 11 filters narrow the results while preserving national ranks. Look up a county to see its points. Compare any two eligible counties and try a salary in the paycheck planner.

## Data

The included data runs offline. See [Reconstruction](REBUILD.md) for checks, decisions and limitations. The original student workspace was unavailable. This reconstruction uses the sources specified in the labs and an additional Census dataset. All website code was written separately from the instructor demo.

- data_clean/county_table.csv is the rebuilt class table with Week 11 measures. Read GEOID as text.
- counties.csv is the expanded table the app reads. Read fips and STATE as text. The Excel workbook preserves codes if you want to inspect them in Excel.
- data_clean/rent_history.csv holds the 141 Zillow months.
- data_clean/join_checks.csv, unused_keys.csv and sources.csv document coverage, unmatched source keys, URLs and SHA-256 hashes.
- Run python build.py only to regenerate the tables. It uses a local data_raw cache or downloads missing sources. Back up the shipped tables before refreshing. Source URLs can change. Run python check.py after rebuilding.

## Class handoff and publishing

Use Claude Code in Local mode to review and continue the project in your fda1-housing workspace. Follow your instructor's AI instructions and disclose the reconstruction and outside assistance. Keep any existing work separate when extracting. Before publishing, review the files and source redistribution terms. Keep raw downloads, private notes, credentials and environments out of Git.

From the clean project folder, sign into GitHub CLI and use a new public repository. Example commands for a new folder with no Git history follow.

```sh
gh auth login
git init -b main
git add .gitignore .streamlit/config.toml app.py coast.py extras.py assets build.py check.py requirements.txt sources.txt README.md REBUILD.md counties.csv data_clean/*.csv
git status
git commit -m "Build First Move county explorer"
gh repo create first-move-finance --public --source=. --remote=origin --push
```

At https://share.streamlit.io choose the public repository, main branch, app.py and Python 3.12. Deploy and test both links signed out. Submit the Streamlit URL and GitHub URL on Blackboard. Push future edits to main.

## Two-minute demonstration

1. Start with Balanced. Each of the four sliders contributes 25%. Open Map and switch between fit, monthly rent and unemployment. Try the Arkansas filter under County rankings.
2. Compare Benton County, AR with Washington County, AR. Their equal-weight scores are 66.23 and 56.48. Benton benefits most from its higher median household income.
3. In What if?, test rent. Set the trial weight to 75%. Washington moves ahead. The lines cross around 70.3% when the three remaining weights stay equal. The main ranking stays unchanged.
4. Enter a salary under Paycheck planner. Open Shortlist, bring over the comparison and download the personalized PDF. The report uses the main weights. Shortlists last for the current session.
5. Open How this works to inspect the sources, missing records, score calculation and join checks. Optional music plays from Ocean Drive FM in the sidebar.

## Assets and attribution

The Miami illustration and 38-second synth loop were created for this project. Audio starts only on request. The map combines county reference points from the 2025 Census Gazetteer with US Atlas state outlines from https://cdn.jsdelivr.net/npm/us-atlas@3/states-10m.json. The license is included in assets/LICENSE.txt. Geography is for display only.

The app and reconstruction were developed with ChatGPT assistance. See REBUILD.md for the data decisions.
