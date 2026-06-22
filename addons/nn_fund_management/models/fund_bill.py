from odoo import models, fields, api
from odoo.exceptions import ValidationError


class FundBill(models.Model):
    _name = "fund.bill"
    _description = "Fund Bill"
    _inherit = [
        "mail.thread",
        "mail.activity.mixin",
        "fund.audit.mixin",
        "fund.security.mixin",
    ]
    _order = "bill_date desc, id desc"

    name = fields.Char(string="Bill Number", default="New", readonly=True, copy=False, tracking=True)

    requisition_id = fields.Many2one(
        "fund.requisition",
        string="Approved Requisition",
        required=True,
        tracking=True,
        domain="[('state', '=', 'approved'), ('remaining_billable_amount', '>', 0)]",
    )

    balance_id = fields.Many2one(
        "fund.balance",
        string="Project / Expense Head",
        related="requisition_id.balance_id",
        store=True,
        readonly=True,
    )

    bill_date = fields.Date(
        string="Bill Date",
        default=fields.Date.context_today,
        required=True,
        tracking=True,
    )

    amount = fields.Monetary(string="Bill Amount", required=True, currency_field="currency_id", tracking=True)

    vendor_name = fields.Char(string="Vendor / Payee", required=True, tracking=True)

    description = fields.Text(string="Description")

    attachment = fields.Binary(string="Bill Attachment")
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
        related="requisition_id.currency_id",
        store=True,
        readonly=True,
    )

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("posted", "Posted"),
            ("reversed", "Reversed"),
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
                vals["name"] = self.env["ir.sequence"].next_by_code("fund.bill") or "New"
        return super().create(vals_list)

    @api.constrains("amount")
    def _check_amount_positive(self):
        for record in self:
            if record.amount <= 0:
                raise ValidationError("Bill amount must be greater than zero.")

    def action_post(self):
        self._check_finance_or_manager("post bills")

        for record in self:
            if record.state != "draft":
                raise ValidationError("Only draft bills can be posted.")

            if record.requisition_id.state != "approved":
                raise ValidationError("Only approved requisitions can be billed.")

            if record.amount > record.requisition_id.remaining_billable_amount:
                raise ValidationError(
                    "Bill amount cannot exceed the requisition's remaining billable amount."
                )

            old_state = record.state
            record.requisition_id.remaining_billable_amount -= record.amount
            record.balance_id.approved_unspent_amount -= record.amount
            record.balance_id.total_spent += record.amount
            record.state = "posted"

            if record.requisition_id.remaining_billable_amount == 0:
                record.requisition_id.state = "closed"

            record._create_audit_log(
                action_type="posted",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description=f"Bill posted for {record.balance_id.name}. Vendor: {record.vendor_name}.",
            )

    def action_reverse(self):
        self._check_finance_or_manager("reverse posted bills")

        for record in self:
            if record.state != "posted":
                raise ValidationError("Only posted bills can be reversed.")

            if record.balance_id.total_spent < record.amount:
                raise ValidationError(
                    "This bill cannot be reversed because the spent balance is lower than the bill amount."
                )

            old_state = record.state

            record.requisition_id.remaining_billable_amount += record.amount
            record.balance_id.approved_unspent_amount += record.amount
            record.balance_id.total_spent -= record.amount

            if record.requisition_id.state == "closed":
                record.requisition_id.state = "approved"

            record.state = "reversed"

            record._create_audit_log(
                action_type="reversed",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description=(
                    f"Bill reversed for {record.balance_id.name}. "
                    f"Amount returned to the requisition remaining billable balance."
                ),
            )

    def action_cancel(self):
        self._check_finance_or_manager("cancel draft bills")

        for record in self:
            if record.state == "posted":
                raise ValidationError("Posted bills cannot be cancelled directly. Use Reverse Bill instead.")

            if record.state == "reversed":
                raise ValidationError("Reversed bills cannot be cancelled.")

            old_state = record.state
            record.state = "cancelled"

            record._create_audit_log(
                action_type="cancelled",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description="Draft bill cancelled.",
            )

    def unlink(self):
        for record in self:
            if record.state != "draft":
                raise ValidationError(
                    "Only draft bills can be deleted. Posted, reversed, or cancelled bills must remain for audit history."
                )
        return super().unlink()