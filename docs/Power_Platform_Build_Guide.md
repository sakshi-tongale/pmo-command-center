# Power Platform Build Guide (cloud version of this project)

Uses the same data model and rules as the local app. Use a Microsoft 365 developer tenant or trial.
Check Microsoft's site for current licence and trial availability.

## 1. SharePoint lists (data layer)
Create a SharePoint site "PMO" and four lists, then import the CSVs from `/data` (Excel -> "Create list from Excel").
- **Projects**: Title (name), ProjectID, Manager (Person), Department (Choice), Client, StartDate, EndDate,
  Budget (Number), ActualCost (Number), PercentComplete (Number), Phase (Choice), Priority (Choice), ApprovalStatus (Choice)
- **Risks**: Title, RiskID, Project (Lookup), Probability (1-5), Impact (1-5), Score (Calculated: =Probability*Impact),
  Owner (Person), Status (Choice: Open/Mitigated/Closed)
- **Milestones**: Title, Project (Lookup), PlannedDate, ActualDate
- **StatusUpdates**: Project (Lookup), UpdateDate, PercentComplete, Comment, SubmittedBy

## 2. Power Apps (canvas app: "PMO Tracker")
Screens: Home (gallery of projects with RAG colour), New Project form, Weekly Status form, Risk form, Milestones.
- Edit forms connected to the SharePoint lists; use `Patch()` for status updates.
- RAG colour on the gallery: `If(ThisItem.RAG="Red", RGBA(214,69,69,1), If(ThisItem.RAG="Amber", RGBA(240,163,10,1), RGBA(46,158,91,1)))`
- Validation: `If(EndDate.SelectedDate <= StartDate.SelectedDate, Notify("End date must be after start date", NotificationType.Error))`

## 3. Power Automate flows
1. **Project approval**: trigger "When an item is created" (Projects) -> "Start and wait for an approval" (PMO Head)
   -> update ApprovalStatus -> email the requester.
2. **Critical risk escalation**: trigger "When an item is created or modified" (Risks) -> Condition `Score >= 15` and
   `Status = Open` -> email PMO Head + project manager, post a Teams message.
3. **Weekly update reminder**: Recurrence (Monday 9:00) -> Get items (Projects, Phase ne 'Closed') -> for each project,
   Get items from StatusUpdates filtered to the last 7 days -> if none, email the manager.
4. **Weekly status digest**: Recurrence (Friday 16:00) -> Get items -> HTML table of Red/Amber projects -> email leadership.

## 4. Power BI (import the CSVs or connect to SharePoint)
Relationships: Projects[project_id] 1->* Risks, Milestones, StatusUpdates.

```DAX
Planned % = DIVIDE(TODAY() - MIN(Projects[start_date]), MAX(Projects[end_date]) - MIN(Projects[start_date])) * 100
Schedule Variance = AVERAGE(Projects[percent_complete]) - [Planned %]
Cost % = DIVIDE(SUM(Projects[actual_cost]), SUM(Projects[budget])) * 100
Cost Variance = [Cost %] - AVERAGE(Projects[percent_complete])
Critical Risks = CALCULATE(COUNTROWS(Risks), Risks[status] = "Open", Risks[score] >= 15)
Milestone Delay = DATEDIFF(MAX(Milestones[planned_date]), MAX(Milestones[actual_date]), DAY)
On-Time % = DIVIDE(CALCULATE(COUNTROWS(Milestones), Milestones[Delay Days] <= 3, NOT ISBLANK(Milestones[actual_date])),
                   CALCULATE(COUNTROWS(Milestones), NOT ISBLANK(Milestones[actual_date])))
RAG = SWITCH(TRUE(),
        [Schedule Variance] < -20 || [Cost Variance] > 20 || [Critical Risks] >= 2, "Red",
        [Schedule Variance] < -10 || [Cost Variance] > 10 || [Critical Risks] = 1, "Amber",
        "Green")
```
Pages: Executive overview (KPI cards, RAG donut), Budget vs Actual (clustered bar), Risk heatmap (matrix of
Probability x Impact), Milestones and SLA (table, line chart of delay). Add slicers for Manager and Department.

## 5. Copilot Studio agent ("PMO Assistant")
Create topics with trigger phrases and a Power Automate / SharePoint action behind each:
- "Which projects are red?" -> query Projects, filter RAG = Red, return the list
- "Critical risks" -> query Risks where Score >= 15 and Status = Open
- "Risks for {project}" -> entity extraction for the project name, then query Risks
- "Overdue milestones" -> query Milestones where PlannedDate < today and ActualDate is blank
Publish to Teams.

## 6. What to show in an interview
Demo order: problem -> BRD -> app (submit an update) -> flow fires an escalation email -> dashboard updates ->
ask the assistant a question -> UAT results. Mention that the local version proves the logic and the
Power Platform version is the deployable one.
