{
    "name": "Fund Management System",
    "version": "1.0.0",
    "summary": "Custom fund management module for incoming funds, allocations, requisitions, bills, transfers, approvals, audit tracking, and dashboard control.",
    "description": """
Fund Management System
======================

A custom Odoo module to manage:
- Fund accounts
- Incoming funds
- Fund allocation
- Fund requisitions
- Bills
- Fund transfers
- GM and MD approval workflow
- Audit history
- Company-based access control
- Fund Command Center dashboard
""",
    "category": "Accounting",
    "author": "Tajwar Al Haque Robin",
    "license": "LGPL-3",
    "depends": [
        "base",
        "mail",
    ],
    "data": [
        "security/security.xml",
        "security/ir.model.access.csv",
        "security/record_rules.xml",
        "data/sequence.xml",
        "views/fund_account_views.xml",
        "views/incoming_fund_views.xml",
        "views/fund_balance_views.xml",
        "views/fund_allocation_views.xml",
        "views/fund_requisition_views.xml",
        "views/fund_bill_views.xml",
        "views/fund_transfer_views.xml",
        "views/audit_log_views.xml",
        "views/fund_dashboard_views.xml",
        "views/menu.xml",
    ],
    "installable": True,
    "application": True,
    "auto_install": False,
}