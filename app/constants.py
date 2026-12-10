"""Shared constants (PLAN.md section 7). Owner: A. Use these exact strings everywhere."""

ROLES = ["partner", "manager", "staff"]
APPROVER_ROLES = ["partner", "manager"]

CLIENT_STAGES = ["lead", "client"]
LEAD_STATUSES = ["new", "contacted", "qualified", "converted", "lost"]

ENGAGEMENT_TYPES = ["audit", "tax"]
ENGAGEMENT_STATUSES = ["planned", "in_progress", "under_review", "completed"]

TIMESHEET_STATUSES = ["draft", "submitted", "approved", "rejected"]

TAX_BASE_DATE_TYPES = ["commencement_date", "basis_period_start"]
TAX_DEADLINE_STATUSES = ["pending", "completed"]

UPCOMING_DAYS = 30
UNVERIFIED_LABEL = "Unverified prototype rule – not verified against LHDN requirements"

LEAD_SOURCES = ["referral", "website", "walk-in", "event", "other"]

# Flash categories map to Bootstrap alert classes.
FLASH_CATEGORIES = ["success", "info", "warning", "danger"]
