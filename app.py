"""PMO Command Center - run with:  streamlit run app.py"""
from datetime import date

import pandas as pd
import plotly.express as px
import streamlit as st

import pmo_core as core

st.set_page_config(page_title="PMO Command Center", page_icon="📊", layout="wide")
RAG_COLORS = {"Green": "#2e9e5b", "Amber": "#f0a30a", "Red": "#d64545"}

projects = core.load("projects")
risks = core.load("risks")
milestones = core.load("milestones")
updates = core.load("status_updates")
m = core.project_metrics(projects, risks, milestones)

st.sidebar.title("📊 PMO Command Center")
page = st.sidebar.radio("Navigate", [
    "Executive Dashboard", "Project Portfolio", "Project Intake & Status Update",
    "Risk Register", "Milestones & SLA", "Automation Center", "Weekly Report", "Assistant"])
st.sidebar.caption("Filters apply to the dashboard")
mgr = st.sidebar.multiselect("Manager", sorted(m.manager.unique()))
dept = st.sidebar.multiselect("Department", sorted(m.department.unique()))
fm = m.copy()
if mgr:
    fm = fm[fm.manager.isin(mgr)]
if dept:
    fm = fm[fm.department.isin(dept)]
active = fm[fm.phase != "Closed"]

# ------------------------------------------------------------------ Dashboard
if page == "Executive Dashboard":
    st.title("Executive Dashboard")
    sla = core.sla_summary(milestones)
    open_risks = risks[(risks.status == "Open") & risks.project_id.isin(fm.project_id)]
    c = st.columns(5)
    c[0].metric("Active projects", len(active))
    c[1].metric("Red projects", int((active.rag == "Red").sum()))
    c[2].metric("Budget used", f"{active.actual_cost.sum() / max(active.budget.sum(), 1) * 100:.0f}%")
    c[3].metric("Critical risks", int((open_risks.score >= core.CRITICAL_SCORE).sum()))
    c[4].metric("Milestone SLA", f"{sla['on_time_pct']}%")

    l, r = st.columns(2)
    rag_counts = active.rag.value_counts().reindex(["Green", "Amber", "Red"]).fillna(0).reset_index()
    rag_counts.columns = ["RAG", "Projects"]
    l.plotly_chart(px.pie(rag_counts, names="RAG", values="Projects", hole=0.5, color="RAG",
                          color_discrete_map=RAG_COLORS, title="Portfolio health (RAG)"),
                   width="stretch")
    bva = active.melt(id_vars="name", value_vars=["budget", "actual_cost"], var_name="Type", value_name="Rs lakh")
    r.plotly_chart(px.bar(bva, x="name", y="Rs lakh", color="Type", barmode="group",
                          title="Budget vs actual (Rs lakh)").update_layout(xaxis_title=""),
                   width="stretch")

    l, r = st.columns(2)
    heat = open_risks.groupby(["probability", "impact"]).size().reset_index(name="count")
    grid = pd.MultiIndex.from_product([range(1, 6), range(1, 6)], names=["probability", "impact"])
    heat = heat.set_index(["probability", "impact"]).reindex(grid, fill_value=0).reset_index()
    l.plotly_chart(px.density_heatmap(heat, x="impact", y="probability", z="count", histfunc="sum",
                                      color_continuous_scale="Reds", title="Risk heatmap (open risks)"),
                   width="stretch")
    sv = active.sort_values("schedule_var")
    r.plotly_chart(px.bar(sv, x="schedule_var", y="name", orientation="h", color="rag",
                          color_discrete_map=RAG_COLORS, title="Schedule variance (% pts, negative = behind)")
                   .update_layout(yaxis_title=""), width="stretch")

    mm = milestones.merge(projects[["project_id", "name", "manager"]], on="project_id")
    mm = mm[mm.project_id.isin(fm.project_id)].dropna(subset=["actual_date"])
    mm["delay"] = (mm.actual_date - mm.planned_date).dt.days
    st.plotly_chart(px.bar(mm.groupby("manager").delay.mean().clip(lower=0).reset_index(),
                           x="manager", y="delay", title="Average milestone delay by manager (days)"),
                    width="stretch")

# ------------------------------------------------------------------ Portfolio
elif page == "Project Portfolio":
    st.title("Project Portfolio")
    show = fm[["project_id", "name", "manager", "department", "client", "phase", "priority",
               "percent_complete", "planned_pct", "schedule_var", "cost_pct", "cost_var",
               "open_risks", "critical_risks", "overdue_milestones", "rag"]]
    st.dataframe(show.style.map(lambda v: f"background-color:{RAG_COLORS.get(v, '')};color:white"
                                if v in RAG_COLORS else "", subset=["rag"]),
                 width="stretch", hide_index=True)
    st.caption("RAG rule: Red if schedule < -20 pts, cost > +20 pts, or 2+ critical risks; "
               "Amber if < -10 / > +10 / 1 critical risk.")

# ------------------------------------------------------------------ Intake & update
elif page == "Project Intake & Status Update":
    st.title("Project Intake & Weekly Status")
    t1, t2 = st.tabs(["➕ New project request", "📝 Weekly status update"])
    with t1:
        with st.form("new_project", clear_on_submit=True):
            c1, c2 = st.columns(2)
            name = c1.text_input("Project name")
            manager = c2.text_input("Project manager")
            department = c1.selectbox("Department", ["Finance", "HR", "Operations", "Sales", "IT", "Supply Chain"])
            client = c2.text_input("Client", "Internal")
            start = c1.date_input("Start date", date.today())
            end = c2.date_input("End date", date.today() + pd.Timedelta(days=180))
            budget = c1.number_input("Budget (Rs lakh)", min_value=1.0, value=50.0)
            priority = c2.selectbox("Priority", ["High", "Medium", "Low"])
            if st.form_submit_button("Submit for approval"):
                if not name or not manager or end <= start:
                    st.error("Name, manager and a valid date range are required.")
                else:
                    new = dict(project_id=core.next_id(projects, "project_id", "P"), name=name, manager=manager,
                               department=department, client=client, start_date=start, end_date=end,
                               budget=budget, actual_cost=0.0, percent_complete=0.0, phase="Initiation",
                               priority=priority)
                    core.save("projects", pd.concat([projects, pd.DataFrame([new])], ignore_index=True))
                    st.success(f"Project {new['project_id']} created in Initiation phase. Refresh to see it.")
    with t2:
        open_p = projects[projects.phase != "Closed"]
        with st.form("status_update", clear_on_submit=True):
            pid = st.selectbox("Project", open_p.project_id,
                               format_func=lambda x: f"{x} - {open_p.set_index('project_id').loc[x, 'name']}")
            pct = st.slider("% complete", 0, 100, 50)
            cost = st.number_input("Actual cost to date (Rs lakh)", min_value=0.0, value=0.0)
            phase = st.selectbox("Phase", ["Initiation", "Planning", "Execution", "Testing", "Closed"], index=2)
            comment = st.text_area("Comment")
            if st.form_submit_button("Submit update"):
                idx = projects.index[projects.project_id == pid][0]
                projects.loc[idx, ["percent_complete", "actual_cost", "phase"]] = [pct, cost, phase]
                core.save("projects", projects)
                upd = dict(update_id=core.next_id(updates, "update_id", "U"), project_id=pid,
                           update_date=date.today(), percent_complete=pct,
                           submitted_by=projects.loc[idx, "manager"], comment=comment)
                core.save("status_updates", pd.concat([updates, pd.DataFrame([upd])], ignore_index=True))
                st.success("Status update saved. Refresh to see the dashboard change.")

# ------------------------------------------------------------------ Risks
elif page == "Risk Register":
    st.title("Risk Register")
    names = projects.set_index("project_id")["name"]
    view = risks.assign(project=risks.project_id.map(names)).sort_values("score", ascending=False)
    st.dataframe(view, width="stretch", hide_index=True)
    with st.expander("➕ Log a new risk"):
        with st.form("new_risk", clear_on_submit=True):
            pid = st.selectbox("Project", projects.project_id, format_func=lambda x: f"{x} - {names[x]}")
            desc = st.text_input("Risk description")
            prob = st.slider("Probability (1-5)", 1, 5, 3)
            imp = st.slider("Impact (1-5)", 1, 5, 3)
            if st.form_submit_button("Log risk") and desc:
                new = dict(risk_id=core.next_id(risks, "risk_id", "R"), project_id=pid, description=desc,
                           probability=prob, impact=imp, score=prob * imp,
                           owner=projects.set_index("project_id").loc[pid, "manager"], status="Open",
                           raised_date=date.today())
                core.save("risks", pd.concat([risks, pd.DataFrame([new])], ignore_index=True))
                st.success(f"Risk {new['risk_id']} logged (score {prob * imp}).")
    with st.expander("✅ Update risk status"):
        with st.form("risk_status"):
            rid = st.selectbox("Risk", risks.risk_id)
            status = st.selectbox("New status", ["Open", "Mitigated", "Closed"])
            if st.form_submit_button("Update"):
                risks.loc[risks.risk_id == rid, "status"] = status
                core.save("risks", risks)
                st.success("Updated.")

# ------------------------------------------------------------------ Milestones
elif page == "Milestones & SLA":
    st.title("Milestones & SLA")
    sla = core.sla_summary(milestones)
    c = st.columns(3)
    c[0].metric("Delivered milestones", sla["delivered"])
    c[1].metric("On-time (within 3 days)", f"{sla['on_time_pct']}%")
    c[2].metric("Avg delay (days)", sla["avg_delay_days"])
    names = projects.set_index("project_id")["name"]
    mm = milestones.assign(project=milestones.project_id.map(names))
    mm["status"] = mm.apply(lambda r: "Done" if pd.notna(r.actual_date) else
                            ("Overdue" if r.planned_date < pd.Timestamp(date.today()) else "Upcoming"), axis=1)
    pick = st.selectbox("Project", ["All"] + list(names.values))
    if pick != "All":
        mm = mm[mm.project == pick]
    st.dataframe(mm, width="stretch", hide_index=True)
    with st.expander("Mark a milestone complete"):
        with st.form("ms"):
            mid = st.selectbox("Milestone", milestones[milestones.actual_date.isna()].milestone_id)
            when = st.date_input("Completed on", date.today())
            if st.form_submit_button("Save"):
                milestones.loc[milestones.milestone_id == mid, "actual_date"] = pd.Timestamp(when)
                core.save("milestones", milestones)
                st.success("Saved.")

# ------------------------------------------------------------------ Automation
elif page == "Automation Center":
    st.title("Automation Center")
    st.caption("Local simulation of the Power Automate flows (see docs/Power_Platform_Build_Guide.md).")
    st.subheader("1. Auto-escalation of critical risks")
    esc = core.escalations(risks, projects)
    st.write(f"{len(esc)} open risk(s) with score >= {core.CRITICAL_SCORE}")
    if st.button("Generate escalation emails"):
        text = core.escalation_emails(esc)
        (core.OUT_DIR / "escalations.txt").write_text(text)
        st.code(text)
    st.subheader("2. Overdue weekly-update reminders")
    stale = core.stale_updates(projects, updates)
    st.dataframe(stale, width="stretch", hide_index=True)
    if st.button("Generate reminder emails"):
        text = core.reminder_emails(stale)
        (core.OUT_DIR / "reminders.txt").write_text(text)
        st.code(text)

# ------------------------------------------------------------------ Report
elif page == "Weekly Report":
    st.title("Weekly Status Report")
    report = core.weekly_report(m, risks, milestones)
    st.markdown(report)
    st.download_button("⬇️ Download report (.md)", report, file_name=f"PMO_weekly_{date.today()}.md")

# ------------------------------------------------------------------ Assistant
else:
    st.title("PMO Assistant")
    st.caption("Local stand-in for the Copilot Studio bot. Ask about projects, risks, milestones or budgets.")
    if "chat" not in st.session_state:
        st.session_state.chat = []
    for role, msg in st.session_state.chat:
        st.chat_message(role).markdown(msg)
    if q := st.chat_input("e.g. Which projects are red?"):
        st.session_state.chat.append(("user", q))
        st.session_state.chat.append(("assistant", core.answer_question(q, m, risks, milestones)))
        st.rerun()
