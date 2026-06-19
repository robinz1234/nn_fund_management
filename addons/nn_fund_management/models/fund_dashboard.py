from odoo import fields, models


class FundDashboard(models.Model):
    _name = "fund.dashboard"
    _description = "Fund Command Center"
    _rec_name = "name"

    name = fields.Char(
        string="Dashboard Name",
        default="Fund Command Center",
        required=True,
    )

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
        required=True,
    )

    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        related="company_id.currency_id",
        store=True,
        readonly=True,
    )

    last_refresh = fields.Datetime(
        string="Last Refreshed",
        compute="_compute_dashboard",
        readonly=True,
    )

    total_received = fields.Monetary(
        string="Total Funds Received",
        currency_field="currency_id",
        compute="_compute_dashboard",
        readonly=True,
    )

    unassigned_balance = fields.Monetary(
        string="Available Unassigned Balance",
        currency_field="currency_id",
        compute="_compute_dashboard",
        readonly=True,
    )

    held_amount = fields.Monetary(
        string="Total Held Amount",
        currency_field="currency_id",
        compute="_compute_dashboard",
        readonly=True,
    )

    assigned_amount = fields.Monetary(
        string="Total Assigned Amount",
        currency_field="currency_id",
        compute="_compute_dashboard",
        readonly=True,
    )

    spent_amount = fields.Monetary(
        string="Total Spent Amount",
        currency_field="currency_id",
        compute="_compute_dashboard",
        readonly=True,
    )

    approved_unspent_amount = fields.Monetary(
        string="Approved but Unspent",
        currency_field="currency_id",
        compute="_compute_dashboard",
        readonly=True,
    )

    available_project_balance = fields.Monetary(
        string="Available Project / Expense Balance",
        currency_field="currency_id",
        compute="_compute_dashboard",
        readonly=True,
    )

    exposure_amount = fields.Monetary(
        string="Attention Amount",
        currency_field="currency_id",
        compute="_compute_dashboard",
        readonly=True,
    )

    pending_allocation_count = fields.Integer(
        string="Pending Allocations",
        compute="_compute_dashboard",
        readonly=True,
    )

    pending_requisition_count = fields.Integer(
        string="Pending Requisitions",
        compute="_compute_dashboard",
        readonly=True,
    )

    pending_transfer_count = fields.Integer(
        string="Pending Transfers",
        compute="_compute_dashboard",
        readonly=True,
    )

    pending_approval_count = fields.Integer(
        string="Total Pending Approvals",
        compute="_compute_dashboard",
        readonly=True,
    )

    posted_bill_count = fields.Integer(
        string="Posted Bills",
        compute="_compute_dashboard",
        readonly=True,
    )

    project_count = fields.Integer(
        string="Projects",
        compute="_compute_dashboard",
        readonly=True,
    )

    expense_head_count = fields.Integer(
        string="Expense Heads",
        compute="_compute_dashboard",
        readonly=True,
    )

    fund_control_score = fields.Float(
        string="Fund Control Score",
        compute="_compute_dashboard",
        readonly=True,
    )

    risk_level = fields.Selection(
        [
            ("stable", "Stable"),
            ("watch", "Watch Closely"),
            ("attention", "Needs Attention"),
        ],
        string="Control Status",
        compute="_compute_dashboard",
        readonly=True,
    )

    control_note = fields.Text(
        string="Control Note",
        compute="_compute_dashboard",
        readonly=True,
    )

    def _compute_dashboard(self):
        Account = self.env["fund.account"]
        Balance = self.env["fund.balance"]
        Allocation = self.env["fund.allocation"]
        Requisition = self.env["fund.requisition"]
        Bill = self.env["fund.bill"]
        Transfer = self.env["fund.transfer"]

        for record in self:
            company = record.company_id or self.env.company
            company_domain = [("company_id", "=", company.id)]

            accounts = Account.search(company_domain)
            balances = Balance.search(company_domain)

            total_received = sum(accounts.mapped("total_received"))
            unassigned_balance = sum(accounts.mapped("available_unassigned_balance"))
            account_hold = sum(accounts.mapped("amount_on_hold"))
            assigned_amount = sum(accounts.mapped("total_assigned"))

            requisition_hold = sum(balances.mapped("requisition_hold"))
            transfer_hold = sum(balances.mapped("transfer_hold"))
            spent_amount = sum(balances.mapped("total_spent"))
            approved_unspent_amount = sum(balances.mapped("approved_unspent_amount"))
            available_project_balance = sum(balances.mapped("available_balance"))

            held_amount = account_hold + requisition_hold + transfer_hold
            exposure_amount = held_amount + approved_unspent_amount

            pending_allocation_count = Allocation.search_count(
                company_domain + [("state", "in", ["submitted", "gm_approved"])]
            )
            pending_requisition_count = Requisition.search_count(
                company_domain + [("state", "in", ["submitted", "gm_approved"])]
            )
            pending_transfer_count = Transfer.search_count(
                company_domain + [("state", "in", ["submitted", "gm_approved"])]
            )

            pending_approval_count = (
                pending_allocation_count
                + pending_requisition_count
                + pending_transfer_count
            )

            posted_bill_count = Bill.search_count(company_domain + [("state", "=", "posted")])
            project_count = Balance.search_count(company_domain + [("balance_type", "=", "project")])
            expense_head_count = Balance.search_count(company_domain + [("balance_type", "=", "expense_head")])

            if total_received <= 0:
                score = 0.0
                risk_level = "attention"
                control_note = (
                    "No confirmed incoming funds detected yet. Confirm incoming funds "
                    "to activate the full command center overview."
                )
            else:
                exposure_ratio = exposure_amount / total_received
                pending_penalty = min(pending_approval_count * 3, 30)
                exposure_penalty = min(exposure_ratio * 35, 35)
                score = max(0.0, 100.0 - pending_penalty - exposure_penalty)

                if score >= 80:
                    risk_level = "stable"
                    control_note = (
                        "Fund position is stable. Balances, holds, approvals, spending, "
                        "and transfers are within a controlled range."
                    )
                elif score >= 55:
                    risk_level = "watch"
                    control_note = (
                        "Some funds are held, approved but unspent, or waiting for approval. "
                        "Review pending approvals and reserved balances."
                    )
                else:
                    risk_level = "attention"
                    control_note = (
                        "High fund exposure detected. Review pending approvals, held amounts, "
                        "approved but unspent requisitions, and recent financial movements."
                    )

            record.last_refresh = fields.Datetime.now()
            record.total_received = total_received
            record.unassigned_balance = unassigned_balance
            record.held_amount = held_amount
            record.assigned_amount = assigned_amount
            record.spent_amount = spent_amount
            record.approved_unspent_amount = approved_unspent_amount
            record.available_project_balance = available_project_balance
            record.exposure_amount = exposure_amount
            record.pending_allocation_count = pending_allocation_count
            record.pending_requisition_count = pending_requisition_count
            record.pending_transfer_count = pending_transfer_count
            record.pending_approval_count = pending_approval_count
            record.posted_bill_count = posted_bill_count
            record.project_count = project_count
            record.expense_head_count = expense_head_count
            record.fund_control_score = round(score, 2)
            record.risk_level = risk_level
            record.control_note = control_note

    def action_refresh_dashboard(self):
        return {
            "type": "ir.actions.client",
            "tag": "reload",
        }

    def _open_records(self, name, model, domain=None):
        self.ensure_one()
        return {
            "type": "ir.actions.act_window",
            "name": name,
            "res_model": model,
            "view_mode": "list,form",
            "domain": domain or [("company_id", "=", self.company_id.id)],
            "target": "current",
        }

    def action_open_fund_accounts(self):
        return self._open_records(
            "Fund Accounts",
            "fund.account",
            [("company_id", "=", self.company_id.id)],
        )

    def action_open_projects(self):
        return self._open_records(
            "Projects / Expense Heads",
            "fund.balance",
            [("company_id", "=", self.company_id.id)],
        )

    def action_open_pending_allocations(self):
        return self._open_records(
            "Pending Fund Allocations",
            "fund.allocation",
            [
                ("company_id", "=", self.company_id.id),
                ("state", "in", ["submitted", "gm_approved"]),
            ],
        )

    def action_open_pending_requisitions(self):
        return self._open_records(
            "Pending Fund Requisitions",
            "fund.requisition",
            [
                ("company_id", "=", self.company_id.id),
                ("state", "in", ["submitted", "gm_approved"]),
            ],
        )

    def action_open_pending_transfers(self):
        return self._open_records(
            "Pending Fund Transfers",
            "fund.transfer",
            [
                ("company_id", "=", self.company_id.id),
                ("state", "in", ["submitted", "gm_approved"]),
            ],
        )

    def action_open_bills(self):
        return self._open_records(
            "Fund Bills",
            "fund.bill",
            [("company_id", "=", self.company_id.id)],
        )

    def action_open_audit_logs(self):
        return self._open_records(
            "Audit Logs",
            "fund.audit.log",
            [("company_id", "=", self.company_id.id)],
        )