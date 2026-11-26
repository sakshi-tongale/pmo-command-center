"""Generates realistic sample data for the PMO Command Center.
Run:  python generate_data.py
Dates are relative to today, so the dashboard always looks current.
"""
import random
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

DATA_DIR = Path(__file__).parent / "data"
DATA_DIR.mkdir(exist_ok=True)
today = date.today()

managers = ["Aarav Sharma", "Neha Kulkarni", "Rohan Deshmukh", "Priya Nair", "Vikram Joshi"]
departments = ["Finance", "HR", "Operations", "Sales", "IT", "Supply Chain"]
clients = ["Internal", "Apex Retail", "BlueWave Logistics", "Meridian Bank", "Orion Pharma", "Zenith Auto"]
names = [
    "ERP Migration", "Customer Portal Revamp", "Data Warehouse Build", "HR Self-Service App",
    "Invoice Automation", "Sales CRM Rollout", "Inventory Tracking System", "Cloud Cost Optimization",
    "Compliance Reporting Suite", "Vendor Onboarding Portal", "Mobile Field App", "BI Dashboard Program",
    "Helpdesk Modernization", "Payroll Integration", "Warehouse Automation", "Contract Management Tool",
    "Expense Management App", "Training LMS Rollout",
]
phases = ["Initiation", "Planning", "Execution", "Testing", "Closed"]
priorities = ["High", "Medium", "Low"]

projects = []
for i, n in enumerate(names, start=1):
    start = today - timedelta(days=random.randint(60, 320))
    duration = random.randint(150, 400)
    end = start + timedelta(days=duration)
    elapsed = min(max((today - start).days / duration, 0), 1)
    pct = float(np.clip(elapsed * 100 + random.randint(-22, 6), 3, 100))
    budget = round(random.uniform(20, 200), 1)  # in INR lakh
    actual = round(budget * (pct / 100) * random.uniform(0.85, 1.3), 1)
    phase = "Closed" if pct >= 98 else random.choice(phases[:4])
    if phase == "Closed":
        pct = 100.0
    projects.append(dict(
        project_id=f"P{i:03d}", name=n, manager=random.choice(managers),
        department=random.choice(departments), client=random.choice(clients),
        start_date=start, end_date=end, budget=budget, actual_cost=actual,
        percent_complete=round(pct, 1), phase=phase, priority=random.choice(priorities),
    ))
projects = pd.DataFrame(projects)

risk_texts = [
    "Key resource attrition", "Scope creep from stakeholders", "Vendor delivery delay",
    "Data quality issues in source systems", "Integration with legacy system failing",
    "Budget overrun due to licence costs", "Delayed requirement sign-off",
    "Security compliance gap", "Low user adoption", "Infrastructure not ready",
]
risks = []
for r in range(1, 46):
    p = projects.sample(1).iloc[0]
    prob, imp = random.randint(1, 5), random.randint(1, 5)
    risks.append(dict(
        risk_id=f"R{r:03d}", project_id=p.project_id, description=random.choice(risk_texts),
        probability=prob, impact=imp, score=prob * imp, owner=p.manager,
        status=random.choices(["Open", "Mitigated", "Closed"], weights=[6, 2, 2])[0],
        raised_date=today - timedelta(days=random.randint(1, 120)),
    ))
risks = pd.DataFrame(risks)

milestones = []
mid = 1
for _, p in projects.iterrows():
    span = (p.end_date - p.start_date).days
    for k, mname in enumerate(["Kick-off", "Design Sign-off", "UAT Complete", "Go-Live"]):
        planned = p.start_date + timedelta(days=int(span * (k + 0.5) / 4.2))
        actual = None
        if planned < today and (p.phase == "Closed" or random.random() < 0.7):
            actual = planned + timedelta(days=random.randint(-3, 25))
            if actual > today:
                actual = today
        milestones.append(dict(
            milestone_id=f"M{mid:03d}", project_id=p.project_id, name=mname,
            planned_date=planned, actual_date=actual,
        ))
        mid += 1
milestones = pd.DataFrame(milestones)

updates = []
uid = 1
for _, p in projects[projects.phase != "Closed"].iterrows():
    last_week = random.choice([0, 0, 0, 1, 2, 3])  # some projects are late with updates
    for w in range(last_week, last_week + 4):
        updates.append(dict(
            update_id=f"U{uid:03d}", project_id=p.project_id,
            update_date=today - timedelta(days=7 * w + random.randint(0, 2)),
            percent_complete=max(p.percent_complete - 3 * w, 1), submitted_by=p.manager,
            comment=random.choice(["On track", "Waiting on client inputs", "Resource crunch",
                                   "Vendor delay under discussion", "UAT in progress"]),
        ))
        uid += 1
updates = pd.DataFrame(updates)

for name, df in [("projects", projects), ("risks", risks), ("milestones", milestones),
                 ("status_updates", updates)]:
    df.to_csv(DATA_DIR / f"{name}.csv", index=False)
    print(f"{name}.csv -> {len(df)} rows")
