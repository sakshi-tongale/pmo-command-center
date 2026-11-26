# PMO Command Center

> **Case study project.** All data is simulated. Built to demonstrate project governance (PMO),
> business analysis and reporting skills relevant to Power Platform / enterprise technology roles.

## The problem
A mid-size company runs ~18 concurrent projects tracked in scattered Excel files. Weekly reports are
compiled by hand, risks are noticed late, and leadership has no single view of delivery health.

## The solution
A single system that provides:
- **Executive dashboard**: RAG health, budget vs actual, risk heatmap, schedule variance, milestone SLA
- **Project intake and weekly status updates** (forms that update the data live)
- **Risk register** with probability x impact scoring
- **Milestone tracking** and on-time SLA
- **Automation**: critical-risk escalation emails and late-update reminders (simulates Power Automate)
- **Auto-generated weekly report** (downloadable)
- **Assistant** that answers questions like "Which projects are red?" (simulates a Copilot Studio bot)

## Screenshots
<!-- Add screenshots to a /screenshots folder, then uncomment: -->
<!-- ![Dashboard](screenshots/dashboard.png) -->
<!-- ![Automation](screenshots/automation.png) -->

## Tech stack
Python, Streamlit, Pandas, Plotly. Documentation and a Power Platform build guide
(SharePoint, Power Apps, Power Automate, Power BI, Copilot Studio) are in `docs/`.

## Run it locally
```bash
pip install -r requirements.txt
python generate_data.py        # creates sample CSVs in /data (re-run any time to reset)
streamlit run app.py           # opens http://localhost:8501
```
If `streamlit` is not recognised, use `python -m streamlit run app.py`.

## Project structure
| File | Purpose |
|---|---|
| `app.py` | Streamlit UI (8 pages) |
| `pmo_core.py` | RAG logic, SLA, escalation, reminders, report, assistant |
| `generate_data.py` | Sample data (18 projects, 45 risks, 72 milestones) |
| `data/*.csv` | Sample data; also importable into Power BI Desktop / SharePoint lists |
| `docs/BRD.md` | Business Requirements Document |
| `docs/Functional_Spec_UserStories_UAT.md` | User stories, acceptance criteria, UAT cases |
| `docs/Power_Platform_Build_Guide.md` | Power Platform build steps, DAX, flows, Copilot topics |

## RAG rules
- **Red:** schedule variance < -20 pts, or cost variance > +20 pts, or 2+ critical risks
- **Amber:** schedule < -10, or cost > +10, or 1 critical risk
- **Critical risk:** probability x impact >= 15
- These thresholds are assumptions and would be agreed with the PMO Head in a real engagement.

## Try the assistant
"Which projects are red?", "Show critical risks", "Which milestones are overdue?",
"Which projects are over budget?", "Risks for ERP Migration"

## Author
Sakahi Tongale | sakshitongale16@gmail.com |
