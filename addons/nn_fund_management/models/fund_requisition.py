from odoo import models, fields, api
from odoo.exceptions import ValidationError


class FundRequisition(models.Model):
    _name = "fund.requisition"
    _description = "Fund Requisition"
    _inherit = [
        "mail.thread",
        "mail.activity.mixin",
        "fund.audit.mixin",
        "fund.security.mixin",
    ]
    _order = "request_date desc, id desc"

    name = fields.Char(
        string="Requisition Number",
        default="New",
        readonly=True,
        copy=False,
        tracking=True,
    )

    balance_id = fields.Many2one(
        "fund.balance",
        string="Project / Expense Head",
        required=True,
        tracking=True,
    )

    amount = fields.Monetary(
        string="Requested Amount",
        required=True,
        currency_field="currency_id",
        tracking=True,
    )

    purpose = fields.Text(
        string="Purpose",
        required=True,
    )

    request_date = fields.Date(
        string="Request Date",
        default=fields.Date.context_today,
        required=True,
        tracking=True,
    )

    required_date = fields.Date(
        string="Required Date",
        tracking=True,
    )

    requested_by = fields.Many2one(
        "res.users",
        string="Requested By",
        default=lambda self: self.env.user,
        required=True,
        tracking=True,
    )

    attachment = fields.Binary(string="Supporting Attachment")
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
        related="balance_id.currency_id",
        store=True,
        readonly=True,
    )

    remaining_billable_amount = fields.Monetary(
        string="Remaining Billable Amount",
        currency_field="currency_id",
        default=0.0,
        readonly=True,
        tracking=True,
    )

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("gm_approved", "GM Approved"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("cancelled", "Cancelled"),
            ("closed", "Closed"),
        ],
        string="Status",
        default="draft",
        tracking=True,
    )

    @api.model_create_multi
    def create(self, vals_list):
        for vals in vals_list:
            if vals.get("name", "New") == "New":
                vals["name"] = self.env["ir.sequence"].next_by_code("fund.requisition") or "New"
        return super().create(vals_list)

    @api.constrains("amount")
    def _check_amount_positive(self):
        for record in self:
            if record.amount <= 0:
                raise ValidationError("Requested amount must be greater than zero.")

    def action_submit(self):
        for record in self:
            if record.state != "draft":
                raise ValidationError("Only draft requisitions can be submitted.")

            if record.amount > record.balance_id.available_balance:
                raise ValidationError(
                    "Requested amount cannot exceed the available project or expense balance."
                )

            old_state = record.state

            record.balance_id.requisition_hold += record.amount
            record.state = "submitted"

            record._create_audit_log(
                action_type="submitted",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description=f"Requisition submitted for {record.balance_id.name}.",
            )

            record._schedule_activity_for_group(
                "nn_fund_management.group_gm_approver",
                summary="GM approval required",
                note=(
                    f"Fund requisition {record.name} requires GM approval. "
                    f"Amount: {record.amount} {record.currency_id.name}. "
                    f"Project / Expense Head: {record.balance_id.name}."
                ),
            )

    def action_gm_approve(self):
        self._check_gm_or_manager()
        self._check_not_own_request("requested_by")

        for record in self:
            if record.state != "submitted":
                raise ValidationError("GM can only approve submitted requisitions.")

            old_state = record.state
            record.state = "gm_approved"

            record._mark_user_activities_done(
                feedback="GM approval completed for this requisition."
            )

            record._create_audit_log(
                action_type="gm_approved",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description=f"Requisition approved at GM level for {record.balance_id.name}.",
            )

            record._schedule_activity_for_group(
                "nn_fund_management.group_md_approver",
                summary="MD approval required",
                note=(
                    f"Fund requisition {record.name} has been approved by GM and now requires MD approval. "
                    f"Amount: {record.amount} {record.currency_id.name}. "
                    f"Project / Expense Head: {record.balance_id.name}."
                ),
            )

    def action_md_approve(self):
        self._check_md_or_manager()
        self._check_not_own_request("requested_by")

        for record in self:
            if record.state != "gm_approved":
                raise ValidationError("MD approval requires GM approval first.")

            if record.balance_id.requisition_hold < record.amount:
                raise ValidationError(
                    "This requisition cannot be approved because the held amount is not available."
                )

            old_state = record.state

            record.balance_id.requisition_hold -= record.amount
            record.balance_id.approved_unspent_amount += record.amount
            record.remaining_billable_amount = record.amount
            record.state = "approved"

            record._mark_user_activities_done(
                feedback="MD approval completed for this requisition."
            )

            record._create_audit_log(
                action_type="md_approved",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description=f"Requisition approved at MD level for {record.balance_id.name}.",
            )

            record._notify_requester(
                summary="Requisition approved",
                note=(
                    f"Your fund requisition {record.name} has been approved. "
                    f"Amount: {record.amount} {record.currency_id.name}. "
                    f"Project / Expense Head: {record.balance_id.name}."
                ),
            )

    def action_reject(self):
        self._check_has_any_group(
            [
                "nn_fund_management.group_gm_approver",
                "nn_fund_management.group_md_approver",
            ],
            "Only a GM Approver, MD Approver, or Fund Manager can reject requisitions.",
        )

        for record in self:
            if record.state not in ["submitted", "gm_approved"]:
                raise ValidationError("Only submitted or GM approved requisitions can be rejected.")

            old_state = record.state

            if record.balance_id.requisition_hold >= record.amount:
                record.balance_id.requisition_hold -= record.amount

            record.state = "rejected"

            record._mark_user_activities_done(
                feedback="Fund requisition rejected."
            )

            record._create_audit_log(
                action_type="rejected",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description=f"Requisition rejected for {record.balance_id.name}. Held amount returned.",
            )

            record._notify_requester(
                summary="Requisition rejected",
                note=(
                    f"Your fund requisition {record.name} has been rejected. "
                    f"The held amount has been returned to the available project or expense balance."
                ),
            )

    def action_cancel(self):
        for record in self:
            if record.state not in ["draft", "submitted"]:
                raise ValidationError("Only draft or submitted requisitions can be cancelled.")

            old_state = record.state

            if record.state == "submitted" and record.balance_id.requisition_hold >= record.amount:
                record.balance_id.requisition_hold -= record.amount

            record.state = "cancelled"

            record._create_audit_log(
                action_type="cancelled",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description=f"Requisition cancelled for {record.balance_id.name}.",
            )

    def action_close(self):
        for record in self:
            if record.state != "approved":
                raise ValidationError("Only approved requisitions can be closed.")

            old_state = record.state
            unused_amount = record.remaining_billable_amount

            if unused_amount > 0:
                if record.balance_id.approved_unspent_amount < unused_amount:
                    raise ValidationError(
                        "This requisition cannot be closed because the approved unspent balance is lower than the unused amount."
                    )

                record.balance_id.approved_unspent_amount -= unused_amount
                record.remaining_billable_amount = 0.0

            record.state = "closed"

            record._create_audit_log(
                action_type="closed",
                old_state=old_state,
                new_state=record.state,
                amount=unused_amount,
                description=f"Requisition closed for {record.balance_id.name}. Unused amount released.",
            )

            record._notify_requester(
                summary="Requisition closed",
                note=(
                    f"Fund requisition {record.name} has been closed. "
                    f"Unused amount released: {unused_amount} {record.currency_id.name}."
                ),
            )