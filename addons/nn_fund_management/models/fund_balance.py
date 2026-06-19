from odoo import models, fields, api
from odoo.exceptions import ValidationError


class FundBalance(models.Model):
    _name = "fund.balance"
    _description = "Project or Expense Head Balance"
    _inherit = ["mail.thread", "mail.activity.mixin"]

    name = fields.Char(string="Name", required=True, tracking=True)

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
    )

    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        default=lambda self: self.env.company.currency_id,
        required=True,
    )

    total_allocated = fields.Monetary(
        string="Total Allocated Fund",
        currency_field="currency_id",
        default=0.0,
        tracking=True,
    )

    available_balance = fields.Monetary(
        string="Available Fund",
        currency_field="currency_id",
        compute="_compute_available_balance",
        store=True,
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

    active = fields.Boolean(default=True)

    @api.depends(
        "total_allocated",
        "requisition_hold",
        "transfer_hold",
        "approved_unspent_amount",
        "total_spent",
        "incoming_transfers",
        "outgoing_transfers",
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
        "requisition_hold",
        "transfer_hold",
        "approved_unspent_amount",
        "total_spent",
        "incoming_transfers",
        "outgoing_transfers",
    )
    def _check_non_negative_amounts(self):
        for record in self:
            values = [
                record.total_allocated,
                record.requisition_hold,
                record.transfer_hold,
                record.approved_unspent_amount,
                record.total_spent,
                record.incoming_transfers,
                record.outgoing_transfers,
            ]

            if any(value < 0 for value in values):
                raise ValidationError("Balance amounts cannot be negative.")

            if record.available_balance < 0:
                raise ValidationError("Available fund balance cannot be negative.")