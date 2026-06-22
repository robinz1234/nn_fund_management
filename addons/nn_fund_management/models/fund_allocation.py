from odoo import models, fields, api
from odoo.exceptions import ValidationError


class FundAllocation(models.Model):
    _name = "fund.allocation"
    _description = "Fund Allocation"
    _inherit = [
        "mail.thread",
        "mail.activity.mixin",
        "fund.audit.mixin",
        "fund.security.mixin",
    ]
    _order = "request_date desc, id desc"

    name = fields.Char(
        string="Request Number",
        default="New",
        readonly=True,
        copy=False,
        tracking=True,
    )

    fund_account_id = fields.Many2one(
        "fund.account",
        string="Fund Account",
        required=True,
        tracking=True,
    )

    balance_id = fields.Many2one(
        "fund.balance",
        string="Project / Expense Head",
        required=True,
        tracking=True,
    )

    amount = fields.Monetary(
        string="Amount",
        required=True,
        currency_field="currency_id",
        tracking=True,
    )

    purpose = fields.Text(
        string="Purpose",
        required=True,
    )

    approval_comment = fields.Text(
        string="Approval / Rejection Comment",
        tracking=True,
    )

    request_date = fields.Date(
        string="Request Date",
        default=fields.Date.context_today,
        required=True,
        tracking=True,
    )

    requested_by = fields.Many2one(
        "res.users",
        string="Requested By",
        default=lambda self: self.env.user,
        required=True,
        tracking=True,
    )

    attachment = fields.Binary(string="Attachment")
    attachment_filename = fields.Char(string="Attachment Filename")

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
        required=True,
    )

    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        related="fund_account_id.currency_id",
        store=True,
        readonly=True,
    )

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("gm_approved", "GM Approved"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        default="draft",
        tracking=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("fund.allocation") or "New"
        return super().create(vals_list)

    @api.constrains("amount")
    def _check_amount_positive(self):
        for record in self:
            if record.amount <= 0:
                raise ValidationError("Allocation amount must be greater than zero.")

    def action_submit(self):
        for record in self:
            if record.state != "draft":
                raise ValidationError("Only draft allocations can be submitted.")

            if record.amount > record.fund_account_id.available_unassigned_balance:
                raise ValidationError(
                    "Allocation amount cannot exceed the available unassigned balance."
                )

            old_state = record.state
            record.fund_account_id.amount_on_hold += record.amount
            record.state = "submitted"

            record._create_audit_log(
                action_type="submitted",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description=f"Allocation submitted for {record.balance_id.name}.",
            )

    def action_gm_approve(self):
        self._check_gm_or_manager()
        self._check_not_own_request("requested_by")

        for record in self:
            if record.state != "submitted":
                raise ValidationError("GM can only approve submitted allocation requests.")

            old_state = record.state
            record.state = "gm_approved"

            record._create_audit_log(
                action_type="gm_approved",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description=f"Allocation approved at GM level for {record.balance_id.name}.",
            )

    def action_md_approve(self):
        self._check_md_or_manager()
        self._check_not_own_request("requested_by")

        for record in self:
            if record.state != "gm_approved":
                raise ValidationError("MD approval requires GM approval first.")

            if record.fund_account_id.amount_on_hold < record.amount:
                raise ValidationError(
                    "This allocation cannot be approved because the held amount is not available."
                )

            old_state = record.state

            record.fund_account_id.amount_on_hold -= record.amount
            record.fund_account_id.total_assigned += record.amount
            record.balance_id.total_allocated += record.amount
            record.state = "approved"

            record._create_audit_log(
                action_type="md_approved",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description=f"Allocation approved at MD level for {record.balance_id.name}.",
            )

    def action_reject(self):
        self._check_has_any_group(
            [
                "nn_fund_management.group_gm_approver",
                "nn_fund_management.group_md_approver",
            ],
            "Only a GM Approver, MD Approver, or Fund Manager can reject allocation requests.",
        )

        for record in self:
            if record.state not in ["submitted", "gm_approved"]:
                raise ValidationError("Only submitted or GM approved allocations can be rejected.")

            old_state = record.state

            if record.fund_account_id.amount_on_hold >= record.amount:
                record.fund_account_id.amount_on_hold -= record.amount

            record.state = "rejected"

            record._create_audit_log(
                action_type="rejected",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description=f"Allocation rejected for {record.balance_id.name}. Held amount returned.",
            )

    def action_cancel(self):
        for record in self:
            if record.state not in ["draft", "submitted"]:
                raise ValidationError("Only draft or submitted allocations can be cancelled.")

            old_state = record.state

            if record.state == "submitted" and record.fund_account_id.amount_on_hold >= record.amount:
                record.fund_account_id.amount_on_hold -= record.amount

            record.state = "cancelled"

            record._create_audit_log(
                action_type="cancelled",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description=f"Allocation cancelled for {record.balance_id.name}.",
            )