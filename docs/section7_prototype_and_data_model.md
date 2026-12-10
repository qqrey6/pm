# 7. Prototype Overview and Data Model

*Draft by A. Target length: about one page. The ER diagram below can be redrawn in draw.io for the PDF.*

## 7.1 Prototype overview

AuditFlow is a web prototype built with Python (Flask), SQLite and server-rendered pages. It runs only on a local machine (bound to 127.0.0.1) and uses synthetic data only. Each of the six required modules is a separate component in one codebase, but all of them read and write one shared database. Client details are entered once, when a lead is created, and every later step refers to that record by its identifier instead of copying it.

| Module | Main functions |
|---|---|
| Client and lead management | Create leads, update lead status, detect possible duplicates, convert a lead to a client |
| Engagement management | Audit and tax engagements, manager and staff assignment, overdue and over-budget flags |
| Tax-deadline register | Configurable (unverified) CP204-related rules, responsible employee, completion evidence |
| Staff planner | Weekly available and allocated hours, over-allocation alert |
| Timesheets and time costing | Submit and approve, no self-approval, actual hours, cost and budget variance |
| Dashboard | Management summary that combines the other modules' data |

## 7.2 Single-source design

Leads and clients are stored in **one table** (`clients`). A record starts with `stage = lead`. Conversion changes the same row to `stage = client` and assigns a client code (for example C0003). No data is copied, so there is no second version that can drift out of date. Engagements and tax deadlines hold only `client_id`, and the client's name and contact details are always read from the single record. Other modules therefore have no input fields for client details: users choose the client from a list.

Before a lead is saved or converted, the system checks for possible duplicates: the same or a similar company name (after removing suffixes such as "Sdn. Bhd."), the same registration number, or the same contact email. The user must confirm before a possible duplicate is saved.

Values such as "overdue", "over budget" and "over-allocated" are **calculated when needed** rather than stored, so they always match the underlying data.

## 7.3 Entity-relationship diagram

```mermaid
erDiagram
    USERS ||--o{ CLIENTS : "creates / converts"
    CLIENTS ||--o{ ENGAGEMENTS : has
    CLIENTS ||--o{ TAX_DEADLINES : has
    USERS ||--o{ ENGAGEMENTS : manages
    ENGAGEMENTS ||--o{ ENGAGEMENT_STAFF : "staffed by"
    USERS ||--o{ ENGAGEMENT_STAFF : "assigned to"
    USERS ||--o{ AVAILABILITY : "available hours per week"
    USERS ||--o{ ALLOCATIONS : "allocated hours"
    ENGAGEMENTS ||--o{ ALLOCATIONS : receives
    USERS ||--o{ TIMESHEETS : submits
    TIMESHEETS ||--|{ TIMESHEET_ENTRIES : contains
    ENGAGEMENTS ||--o{ TIMESHEET_ENTRIES : "charged to"
    TAX_RULES ||--o{ TAX_DEADLINES : generates
    ENGAGEMENTS |o--o{ TAX_DEADLINES : "linked to"
    USERS ||--o{ TAX_DEADLINES : "responsible for"
```

## 7.4 Main tables

| Table | Purpose | Key fields |
|---|---|---|
| users | Staff and their role | role (partner / manager / staff), weekly_capacity_hours, cost_rate |
| clients | Leads and clients (single source) | stage, lead_status, client_code, company_name, registration_no, fye_month |
| engagements | Audit and tax jobs | client_id, type, manager_id, start_date, deadline, budgeted_hours, status |
| engagement_staff | Staff assigned to an engagement | engagement_id, user_id |
| availability / allocations | Weekly capacity and planned hours | user_id, week_start, hours |
| timesheets / timesheet_entries | Weekly time records and approval | status, reviewed_by_id, engagement_id, hours |
| tax_rules / tax_deadlines | Configurable rules and dated milestones | base_date_type, offsets, due_date, responsible_user_id, evidence_note |

## 7.5 Controls built into the data layer

- Database constraints reject invalid data: a deadline before the start date, zero or negative hours, and duplicate staff assignments.
- Foreign keys are enforced, and records that are still in use cannot be deleted.
- Permission checks (for example, only managers and partners approve timesheets, and nobody approves their own) run on the server, not only in the user interface.
- The prototype uses a "switch user" page instead of passwords. The security plan (Section 6) describes the authentication a real deployment would need.
