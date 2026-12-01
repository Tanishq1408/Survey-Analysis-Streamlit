# Healthy Employees: Challenge 4 prototype

Interactive Streamlit app for Stefan (SMO HR). Built on the OSMI Mental Health in Tech Survey.
HTW Berlin · MPMD 3.1 · advisory, aggregate and voluntary. **Not a diagnosis. No hiring or HR decisions.**

## What is in the app

| Page | For | What it does |
|---|---|---|
| Overview | HR | The six KPIs from the Power BI report, filters, biggest blind spot |
| Support gap finder | HR | Per lever: communication gap (people don't know) or programme gap (missing)? Heatmap by size / country / sector / remote |
| Impact simulator | HR | What-if sliders: if X% of "don't know" or "no" moved to "yes", how does fear of consequences change? Bootstrap range, headcount translation |
| Our pulse vs benchmark | HR | Upload SMO's own survey CSV, compare with OSMI, break down by department (groups under 10 hidden) |
| Private self-check | Employee | Skippable, in-session Low / Medium / High band with real hit-rates and a driver chart. Nothing stored |
| Support & resources | Employee | Helplines and company contact slot. Linked from every page |
| Trust centre | Project | AUC, ROC, band reliability, gender fairness check, guardrails, limits |
| Project & data | Project | CRISP-DM status, KPI definitions, data dictionary, why `work_interfere` is excluded, open questions for Stefan |

## Run it on your computer (step by step)

1. Install Python 3.10 or newer (python.org). Check with `python --version`.
2. Open a terminal in this folder (`healthy-employees-app`).
3. Create an isolated environment:
   - Mac / Linux: `python -m venv .venv && source .venv/bin/activate`
   - Windows: `python -m venv .venv` then `.venv\Scripts\activate`
4. Install the packages: `pip install -r requirements.txt`
5. Start the app: `streamlit run app.py`
6. Your browser opens at http://localhost:8501. The first page load trains the model once (a few seconds).

## Put it online (Streamlit Community Cloud, free)

1. Create a GitHub repository, for example `healthy-employees-app`, and upload everything in this folder
   (keep the folder structure: `app.py`, `core/`, `views/`, `data/`, `.streamlit/`, `requirements.txt`).
   Or add the folder to your existing `survey-analysis` repo and note the subfolder.
2. Go to https://share.streamlit.io and sign in with GitHub.
3. Click **Create app**, pick the repository and branch, and set **Main file path** to `app.py`
   (or `healthy-employees-app/app.py` if it is in a subfolder).
4. Open **Advanced settings** and choose Python 3.12 or 3.13.
5. Click **Deploy**. You get a public link in 2 to 3 minutes. Every `git push` redeploys automatically.

## Before showing it to Stefan

- Replace the company contact placeholder in `core/resources.py` and re-check every helpline number and link.
- The Employer Support Index here is 31.4, the Power BI report shows 31.2. Pick one definition (`ESI_MAP` in `core/data.py`).
- Do not put real employee data into the public deployment. Use the upload page only on a private deployment.

## How it is built

```
app.py                 navigation, page config, sidebar guardrail text
core/data.py           loading, Employer Support Index, KPIs, filters, privacy guard (k >= 10)
core/model.py          the team's pipeline rebuilt at start-up (AUC 0.7654 reproduced), bands, fairness table
core/simulator.py      association-based what-if engine (bootstrap logistic regression)
core/charts.py         shared charts
core/theme.py          colours, CSS, KPI cards
core/resources.py      support contacts
views/*.py             one file per page
data/osmi_clean.csv    the cleaned survey (no timestamps, states or comments)
```

Model: L1 logistic regression, 75/25 stratified split, random_state 42, `work_interfere` excluded (leakage).
The app defaults to the version **without gender** (test AUC 0.750 versus 0.765 with gender).
