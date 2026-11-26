"""Business logic for the PMO Command Center (kept separate from the UI so it is testable)."""
from datetime import date
from pathlib import Path

import pandas as pd

DATA_DIR = Path(__file__).parent / "data"
OUT_DIR = Path(__file__).parent / "outputs"
OUT_DIR.mkdir(exist_ok=True)
DATE_COLS = {
    "projects": ["start_date", "end_date"],
    "risks": ["raised_date"],
    "milestones": ["planned_date", "actual_date"],
    "status_updates": ["update_date"],
}

CRITICAL_SCORE = 15      # risk score (probability x impact) that triggers escalation
UPDATE_STALE_DAYS = 7    # no status update within this many days -> reminder


def load(name: str) -> pd.DataFrame:
    return pd.read_csv(DATA_DIR / f"{name}.csv", parse_dates=DATE_COLS[name])


def save(name: str, df: pd.DataFrame) -> None:
    df.to_csv(DATA_DIR / f"{name}.csv", index=False)


def next_id(df: pd.DataFrame, col: str, prefix: str) -> str:
    nums = df[col].str.extract(r"(\d+)")[0].astype(int)
    return f"{prefix}{(nums.max() if len(nums) else 0) + 1:03d}"


def _rag(row) -> str:
    if row.phase == "Closed":
        return "Green"
    if row.schedule_var < -20 or row.cost_var > 20 or row.critical_risks >= 2:
        return "Red"
    if row.schedule_var < -10 or row.cost_var > 10 or row.critical_risks == 1:
        return "Amber"
    return "Green"


def project_metrics(projects, risks, milestones) -> pd.DataFrame:
    today = pd.Timestamp(date.today())
    p = projects.copy()
    total = (p.end_date - p.start_date).dt.days.clip(lower=1)
    elapsed = (today - p.start_date).dt.days.clip(lower=0)
    p["planned_pct"] = (elapsed / total * 100).clip(0, 100).round(1)
    p["schedule_var"] = (p.percent_complete - p.planned_pct).round(1)      # negative = behind
    p["cost_pct"] = (p.actual_cost / p.budget * 100).round(1)
    p["cost_var"] = (p.cost_pct - p.percent_complete).round(1)             # positive = overspend
    open_r = risks[risks.status == "Open"]
    p["open_risks"] = p.project_id.map(open_r.groupby("project_id").size()).fillna(0).astype(int)
    crit = open_r[open_r.score >= CRITICAL_SCORE]
    p["critical_risks"] = p.project_id.map(crit.groupby("project_id").size()).fillna(0).astype(int)
    overdue = milestones[(milestones.planned_date < today) & (milestones.actual_date.isna())]
    p["overdue_milestones"] = p.project_id.map(overdue.groupby("project_id").size()).fillna(0).astype(int)
    p["rag"] = p.apply(_rag, axis=1)
    return p


def sla_summary(milestones) -> dict:
    """Milestone SLA = delivered on or before planned date (within 3 days grace)."""
    done = milestones.dropna(subset=["actual_date"]).copy()
    if done.empty:
        return {"on_time_pct": 0.0, "avg_delay_days": 0.0, "delivered": 0}
    done["delay"] = (done.actual_date - done.planned_date).dt.days
    return {
        "on_time_pct": round((done.delay <= 3).mean() * 100, 1),
        "avg_delay_days": round(done.delay.clip(lower=0).mean(), 1),
        "delivered": len(done),
    }


def escalations(risks, projects) -> pd.DataFrame:
    r = risks[(risks.status == "Open") & (risks.score >= CRITICAL_SCORE)]
    r = r.merge(projects[["project_id", "name", "manager"]], on="project_id")
    return r.sort_values("score", ascending=False)


def escalation_emails(esc: pd.DataFrame) -> str:
    if esc.empty:
        return "No critical risks to escalate."
    blocks = []
    for _, r in esc.iterrows():
        blocks.append(
            f"To: PMO Head\nCc: {r.manager}\n"
            f"Subject: [ESCALATION] {r['name']} - {r.description} (score {r.score})\n\n"
            f"Risk {r.risk_id} on project '{r['name']}' has a score of {r.score} "
            f"(probability {r.probability} x impact {r.impact}) and is still OPEN. "
            f"Raised on {r.raised_date.date()}. Please review the mitigation plan.\n" + "-" * 60
        )
    return "\n".join(blocks)


def stale_updates(projects, updates) -> pd.DataFrame:
    today = pd.Timestamp(date.today())
    last = updates.groupby("project_id").update_date.max()
    p = projects[projects.phase != "Closed"].copy()
    p["last_update"] = p.project_id.map(last)
    p["days_since_update"] = (today - p.last_update).dt.days
    return p[(p.days_since_update.isna()) | (p.days_since_update > UPDATE_STALE_DAYS)][
        ["project_id", "name", "manager", "last_update", "days_since_update"]
    ]


def reminder_emails(stale: pd.DataFrame) -> str:
    if stale.empty:
        return "All projects have submitted weekly updates."
    out = []
    for _, r in stale.iterrows():
        d = "never" if pd.isna(r.days_since_update) else f"{int(r.days_since_update)} days ago"
        out.append(f"To: {r.manager}\nSubject: Reminder - weekly status update for {r['name']}\n\n"
                   f"Your last update was {d}. Please submit this week's status.\n" + "-" * 60)
    return "\n".join(out)


def weekly_report(m: pd.DataFrame, risks, milestones) -> str:
    today = date.today()
    active = m[m.phase != "Closed"]
    rag = active.rag.value_counts()
    sla = sla_summary(milestones)
    lines = [
        f"# Weekly PMO Status Report - {today:%d %b %Y}", "",
        "## Executive summary",
        f"- Active projects: {len(active)} (Red: {rag.get('Red', 0)}, Amber: {rag.get('Amber', 0)}, "
        f"Green: {rag.get('Green', 0)})",
        f"- Total budget: Rs {active.budget.sum():,.1f} L | Actual spend: Rs {active.actual_cost.sum():,.1f} L",
        f"- Open risks: {int((risks.status == 'Open').sum())} "
        f"(critical: {int(((risks.status == 'Open') & (risks.score >= CRITICAL_SCORE)).sum())})",
        f"- Milestone SLA: {sla['on_time_pct']}% on time, average delay {sla['avg_delay_days']} days", "",
        "## Projects needing attention (Red)",
    ]
    red = active[active.rag == "Red"]
    if red.empty:
        lines.append("- None")
    for _, r in red.iterrows():
        lines.append(f"- **{r['name']}** ({r.manager}): schedule variance {r.schedule_var}%, "
                     f"cost variance {r.cost_var}%, {r.critical_risks} critical risk(s), "
                     f"{r.overdue_milestones} overdue milestone(s)")
    lines += ["", "## Amber watch-list"]
    amber = active[active.rag == "Amber"]
    if amber.empty:
        lines.append("- None")
    for _, r in amber.iterrows():
        lines.append(f"- {r['name']} ({r.manager}): schedule {r.schedule_var}%, cost {r.cost_var}%")
    return "\n".join(lines)


def answer_question(q: str, m: pd.DataFrame, risks, milestones) -> str:
    """Rule-based assistant (local stand-in for the Copilot Studio bot)."""
    ql = q.lower()
    active = m[m.phase != "Closed"]
    # project-specific lookups
    for _, p in m.iterrows():
        if p["name"].lower() in ql:
            pr = risks[(risks.project_id == p.project_id) & (risks.status == "Open")]
            txt = (f"**{p['name']}** - status **{p.rag}**, manager {p.manager}, phase {p.phase}.\n\n"
                   f"Progress {p.percent_complete}% vs planned {p.planned_pct}%, "
                   f"budget used {p.cost_pct}%, {p.overdue_milestones} overdue milestone(s).")
            if "risk" in ql:
                txt += "\n\nOpen risks:\n" + (
                    "\n".join(f"- {r.description} (score {r.score})" for _, r in pr.iterrows()) or "- none")
            return txt
    for rag in ["red", "amber", "green"]:
        if rag in ql:
            sub = active[active.rag == rag.capitalize()]
            return f"{len(sub)} {rag} project(s):\n" + "\n".join(
                f"- {r['name']} ({r.manager})" for _, r in sub.iterrows())
    if "risk" in ql:
        esc = risks[(risks.status == "Open") & (risks.score >= CRITICAL_SCORE)]
        names = m.set_index("project_id")["name"]
        return f"{len(esc)} critical open risk(s):\n" + "\n".join(
            f"- {names[r.project_id]}: {r.description} (score {r.score})" for _, r in esc.iterrows())
    if "overdue" in ql or "milestone" in ql or "delay" in ql:
        sub = active[active.overdue_milestones > 0].sort_values("overdue_milestones", ascending=False)
        return "Projects with overdue milestones:\n" + "\n".join(
            f"- {r['name']}: {r.overdue_milestones}" for _, r in sub.iterrows())
    if "budget" in ql or "cost" in ql or "overspend" in ql:
        sub = active[active.cost_var > 10].sort_values("cost_var", ascending=False)
        return "Projects overspending (cost % ahead of progress %):\n" + "\n".join(
            f"- {r['name']}: +{r.cost_var} pts" for _, r in sub.iterrows())
    for mg in m.manager.unique():
        if mg.lower().split()[0] in ql:
            sub = active[active.manager == mg]
            return f"{mg} manages {len(sub)} active project(s):\n" + "\n".join(
                f"- {r['name']} ({r.rag})" for _, r in sub.iterrows())
    return ("Try: 'Which projects are red?', 'Show critical risks', 'Which milestones are overdue?', "
            "'Which projects are over budget?', 'Risks for ERP Migration', or a manager's first name.")
