# Functional Specification, User Stories and UAT

## Data model
| Table | Key fields |
|---|---|
| Projects | project_id, name, manager, department, client, start/end date, budget, actual_cost, percent_complete, phase, priority |
| Risks | risk_id, project_id, description, probability, impact, score, owner, status, raised_date |
| Milestones | milestone_id, project_id, name, planned_date, actual_date |
| StatusUpdates | update_id, project_id, update_date, percent_complete, submitted_by, comment |

## Calculated fields
- planned % = days elapsed / total days x 100
- schedule variance = percent_complete - planned %  (negative = behind)
- cost % = actual_cost / budget x 100; cost variance = cost % - percent_complete (positive = overspend)
- risk score = probability x impact; critical if >= 15
- RAG: see README

## User stories
| ID | Story | Acceptance criteria |
|---|---|---|
| US-01 | As a PM, I want to raise a project request so it enters the portfolio | Required fields validated; end date after start date; new project starts in Initiation with 0% |
| US-02 | As a PM, I want to submit weekly status quickly | Update saved with date; project % and cost refresh; appears on dashboard |
| US-03 | As a PM, I want to log risks | Score auto-calculated; status defaults to Open |
| US-04 | As the PMO Head, I want critical risks escalated automatically | Every open risk with score >= 15 appears in escalation list and generates an email |
| US-05 | As the PMO Head, I want reminders for late updates | Projects with no update in 7+ days listed; reminder generated per manager |
| US-06 | As an executive, I want a single dashboard | Shows RAG split, budget vs actual, risk heatmap, SLA; filterable by manager and department |
| US-07 | As the PMO Head, I want an auto weekly report | Report lists Red and Amber projects with variances; downloadable |
| US-08 | As a user, I want to ask questions in plain language | Assistant answers red/amber lists, critical risks, overdue milestones, over-budget projects |

## UAT test cases
| ID | Steps | Expected result | Pass/Fail |
|---|---|---|---|
| UAT-01 | Submit a new project with end date before start date | Error shown, record not saved | |
| UAT-02 | Submit a valid new project | Appears in Portfolio with phase Initiation | |
| UAT-03 | Submit a status update of 80% on a project | Portfolio shows 80%; RAG recalculates | |
| UAT-04 | Log a risk with probability 5, impact 4 | Score = 20; appears in Automation Center escalations | |
| UAT-05 | Mark a risk Mitigated | It disappears from escalations | |
| UAT-06 | Mark an overdue milestone complete | Overdue count for that project drops | |
| UAT-07 | Filter dashboard by one manager | KPIs and charts change to that manager only | |
| UAT-08 | Ask the assistant "Which projects are red?" | Lists only Red active projects | |
| UAT-09 | Download weekly report | File downloads and matches dashboard counts | |
| UAT-10 | Generate reminder emails | One email per manager with a stale project | |

## Defect log (template)
| Defect ID | Description | Severity | Status | Fix |
|---|---|---|---|---|

## Agile backlog (3 sprints)
- **Sprint 1:** US-01, US-02, US-03 (data capture)
- **Sprint 2:** US-04, US-05, US-07 (automation and reporting)
- **Sprint 3:** US-06, US-08 and UAT (dashboard and assistant)
