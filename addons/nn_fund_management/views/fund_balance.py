from odoo import api, fields, models
from odoo.exceptions import ValidationError


class FundBalance(models.Model):
    _name = "fund.balance"
    _description = "Project / Expense Head Balance"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name asc"

    name = fields.Char(
        string="Name",
        required=True,
        tracking=True,
    )

    balance_type = fields.Selection(
        [
            ("project", "Project"),
            ("expense_head", "Expense Head"),
        ],
        string="Type",
        required=True,
        default="project",
        tracking=True,
    )

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
        required=True,
        tracking=True,
    )

    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id,
        required=True,
        tracking=True,
    )

    total_allocated = fields.Monetary(
        string="Total Allocated Fund",
        currency_field="currency_id",
        default=0.0,
        tracking=True,
    )

    incoming_transfers = fields.Monetary(
        string="Incoming Transfers",
        currency_field="currency_id",
        default=0.0,
        tracking=True,
    )

    outgoing_transfers = fields.Monetary(
        string="Outgoing Transfers",
        currency_field="currency_id",
        default=0.0,
        tracking=True,
    )

    requisition_hold = fields.Monetary(
        string="Requisition Hold",
        currency_field="currency_id",
        default=0.0,
        tracking=True,
    )

    transfer_hold = fields.Monetary(
        string="Transfer Hold",
        currency_field="currency_id",
        default=0.0,
        tracking=True,
    )

    approved_unspent_amount = fields.Monetary(
        string="Approved but Unspent Amount",
        currency_field="currency_id",
        default=0.0,
        tracking=True,
    )

    total_spent = fields.Monetary(
        string="Total Spent Amount",
        currency_field="currency_id",
        default=0.0,
        tracking=True,
    )

    available_balance = fields.Monetary(
        string="Available Fund",
        currency_field="currency_id",
        compute="_compute_available_balance",
        store=True,
        readonly=True,
    )

    @api.depends(
        "total_allocated",
        "incoming_transfers",
        "outgoing_transfers",
        "requisition_hold",
        "transfer_hold",
        "approved_unspent_amount",
        "total_spent",
    )
    def _compute_available_balance(self):
        for record in self:
            record.available_balance = (
                record.total_allocated
                + record.incoming_transfers
                - record.outgoing_transfers
                - record.requisition_hold
                - record.transfer_hold
                - record.approved_unspent_amount
                - record.total_spent
            )

    @api.constrains(
        "total_allocated",
        "incoming_transfers",
        "outgoing_transfers",
        "requisition_hold",
        "transfer_hold",
        "approved_unspent_amount",
        "total_spent",
        "available_balance",
    )
    def _check_non_negative_balances(self):
        for record in self:
            if record.total_allocated < 0:
                raise ValidationError("Total allocated fund cannot be negative.")

            if record.incoming_transfers < 0:
                raise ValidationError("Incoming transfers cannot be negative.")

            if record.outgoing_transfers < 0:
                raise ValidationError("Outgoing transfers cannot be negative.")

            if record.requisition_hold < 0:
                raise ValidationError("Requisition hold cannot be negative.")

            if record.transfer_hold < 0:
                raise ValidationError("Transfer hold cannot be negative.")

            if record.approved_unspent_amount < 0:
                raise ValidationError("Approved but unspent amount cannot be negative.")

            if record.total_spent < 0:
                raise ValidationError("Total spent amount cannot be negative.")

            if record.available_balance < 0:
                raise ValidationError("Available fund cannot be negative.")