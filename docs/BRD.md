# Business Requirements Document - PMO Command Center

**Prepared by:** Sakshi Tongale | **Version:** 1.0 | **Type:** Self-initiated case study (simulated client)

## 1. Background
A mid-size company runs 15-20 concurrent technology projects. Status is tracked in separate Excel
files, reports are compiled manually every Friday, and leadership has no single view of delivery health.

## 2. Problem statement
- Weekly reporting takes about 6-8 PMO hours.
- Risks are noticed late; there is no escalation rule.
- Project managers skip or delay status updates.
- Budget and schedule variance are not visible until a project is already in trouble.

## 3. Objectives
1. One source of truth for projects, risks, milestones and costs.
2. Standard RAG status calculated by rules, not opinion.
3. Automated escalation of critical risks and reminders for late updates.
4. Executive dashboard and auto-generated weekly report.

## 4. Scope
**In scope:** project intake, weekly status, risk register, milestone/SLA tracking, RAG, dashboard,
automation, weekly report, FAQ assistant. **Out of scope:** timesheets, resource planning, invoicing.

## 5. Stakeholders
| Stakeholder | Interest |
|---|---|
| PMO Head | Portfolio visibility, governance |
| Project Managers | Quick status and risk entry |
| Executive sponsors | Concise dashboard |
| Business users / clients | Transparency on delivery |

## 6. Business requirements
| ID | Requirement | Priority |
|---|---|---|
| BR-01 | Capture new project requests with an approval step | High |
| BR-02 | Weekly status update per project (% complete, cost, comment) | High |
| BR-03 | Risk register with probability x impact scoring | High |
| BR-04 | RAG status from schedule, cost and risk rules | High |
| BR-05 | Auto-escalate open risks with score >= 15 | High |
| BR-06 | Remind managers with no update in 7 days | Medium |
| BR-07 | Milestone tracking and SLA (on-time %) | Medium |
| BR-08 | Executive dashboard with filters | High |
| BR-09 | Auto weekly report | Medium |
| BR-10 | Natural-language Q&A on portfolio data | Low |

## 7. Assumptions and constraints
Data volume is small (<1,000 rows per table). Users have Microsoft 365 licences. Currency is INR lakh.

## 8. Success metrics (targets for the simulated case)
- Weekly report preparation time: 6-8 hours down to under 30 minutes.
- Status-update compliance above 90%.
- Critical risks escalated within 1 day of logging.

## 9. As-is vs to-be process
**As-is:** PM emails Excel -> PMO consolidates -> manual report -> sent to leadership (Friday).
**To-be:** PM submits update in app -> flows validate and notify -> dashboard refreshes -> report generated.
(Draw these two flows in Visio / draw.io and add them here.)
