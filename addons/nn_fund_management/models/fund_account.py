from odoo import api, fields, models
from odoo.exceptions import ValidationError


class FundAccount(models.Model):
    _name = "fund.account"
    _description = "Fund Account"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _order = "name asc"

    name = fields.Char(
        string="Account Name",
        required=True,
        tracking=True,
    )

    account_type = fields.Selection(
        [
            ("bank", "Bank"),
            ("cash", "Cash"),
            ("other", "Other"),
        ],
        string="Account Type",
        required=True,
        default="bank",
        tracking=True,
    )

    bank_name = fields.Char(
        string="Bank Name",
        tracking=True,
    )

    account_number = fields.Char(
        string="Account Number",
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

    total_received = fields.Monetary(
        string="Total Received",
        currency_field="currency_id",
        default=0.0,
        tracking=True,
    )

    amount_on_hold = fields.Monetary(
        string="Amount on Hold",
        currency_field="currency_id",
        default=0.0,
        tracking=True,
    )

    total_assigned = fields.Monetary(
        string="Total Assigned",
        currency_field="currency_id",
        default=0.0,
        tracking=True,
    )

    total_spent = fields.Monetary(
        string="Total Spent",
        currency_field="currency_id",
        default=0.0,
        tracking=True,
    )

    available_unassigned_balance = fields.Monetary(
        string="Available Unassigned Balance",
        currency_field="currency_id",
        compute="_compute_available_unassigned_balance",
        store=True,
        readonly=True,
    )

    @api.depends("total_received", "amount_on_hold", "total_assigned")
    def _compute_available_unassigned_balance(self):
        for record in self:
            record.available_unassigned_balance = (
                record.total_received
                - record.amount_on_hold
                - record.total_assigned
            )

    @api.constrains(
        "total_received",
        "amount_on_hold",
        "total_assigned",
        "total_spent",
        "available_unassigned_balance",
    )
    def _check_non_negative_balances(self):
        for record in self:
            if record.total_received < 0:
                raise ValidationError("Total received cannot be negative.")

            if record.amount_on_hold < 0:
                raise ValidationError("Amount on hold cannot be negative.")

            if record.total_assigned < 0:
                raise ValidationError("Total assigned cannot be negative.")

            if record.total_spent < 0:
                raise ValidationError("Total spent cannot be negative.")

            if record.available_unassigned_balance < 0:
                raise ValidationError("Available unassigned balance cannot be negative.")