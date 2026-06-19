from odoo import models, fields, api
from odoo.exceptions import ValidationError


class IncomingFund(models.Model):
    _name = "fund.incoming"
    _description = "Incoming Fund"
    _inherit = [
        "mail.thread",
        "mail.activity.mixin",
        "fund.audit.mixin",
        "fund.security.mixin",
    ]
    _order = "date desc, id desc"

    name = fields.Char(
        string="Reference",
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

    date = fields.Date(
        string="Date",
        default=fields.Date.context_today,
        required=True,
        tracking=True,
    )

    amount = fields.Monetary(
        string="Amount",
        required=True,
        currency_field="currency_id",
        tracking=True,
    )

    transaction_reference = fields.Char(
        string="Transaction Reference",
        required=True,
        tracking=True,
    )

    sender_source = fields.Char(string="Sender / Source")
    description = fields.Text(string="Description")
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
            ("confirmed", "Confirmed"),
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
                vals["name"] = self.env["ir.sequence"].next_by_code("fund.incoming") or "New"
        return super().create(vals_list)

    @api.constrains("amount")
    def _check_amount_positive(self):
        for record in self:
            if record.amount <= 0:
                raise ValidationError("Incoming fund amount must be greater than zero.")

    def action_confirm(self):
        self._check_finance_or_manager("confirm incoming funds")

        for record in self:
            if record.state != "draft":
                raise ValidationError("Only draft incoming funds can be confirmed.")

            duplicate = self.search(
                [
                    ("id", "!=", record.id),
                    ("fund_account_id", "=", record.fund_account_id.id),
                    ("transaction_reference", "=", record.transaction_reference),
                    ("state", "=", "confirmed"),
                ],
                limit=1,
            )

            if duplicate:
                raise ValidationError(
                    "This transaction reference has already been used for this fund account."
                )

            old_state = record.state
            record.fund_account_id.total_received += record.amount
            record.state = "confirmed"

            record._create_audit_log(
                action_type="confirmed",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description=f"Incoming fund confirmed for {record.fund_account_id.name}.",
            )

    def action_cancel(self):
        self._check_finance_or_manager("cancel incoming funds")

        for record in self:
            if record.state == "confirmed":
                raise ValidationError("Confirmed incoming funds cannot be cancelled directly.")

            old_state = record.state
            record.state = "cancelled"

            record._create_audit_log(
                action_type="cancelled",
                old_state=old_state,
                new_state=record.state,
                amount=record.amount,
                description="Incoming fund cancelled.",
            )

    def unlink(self):
        for record in self:
            if record.state != "draft":
                raise ValidationError(
                    "Only draft incoming funds can be deleted. Confirmed or cancelled records must remain for audit history."
                )
        return super().unlink()