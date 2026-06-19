from odoo import api, fields, models
from odoo.exceptions import ValidationError


class FundAuditLog(models.Model):
    _name = "fund.audit.log"
    _description = "Fund Audit Log"
    _order = "action_date desc, id desc"

    name = fields.Char(
        string="Log Title",
        default="Audit Log",
        readonly=True,
    )

    action_date = fields.Datetime(
        string="Action Date",
        default=fields.Datetime.now,
        required=True,
        readonly=True,
    )

    user_id = fields.Many2one(
        "res.users",
        string="User",
        default=lambda self: self.env.user,
        required=True,
        readonly=True,
    )

    action_type = fields.Selection(
        [
            ("created", "Created"),
            ("submitted", "Submitted"),
            ("gm_approved", "GM Approved"),
            ("md_approved", "MD Approved"),
            ("confirmed", "Confirmed"),
            ("posted", "Posted"),
            ("reversed", "Reversed"),
            ("rejected", "Rejected"),
            ("cancelled", "Cancelled"),
            ("closed", "Closed"),
            ("updated", "Updated"),
        ],
        string="Action Type",
        required=True,
        readonly=True,
    )

    model_name = fields.Char(
        string="Model",
        readonly=True,
    )

    record_id = fields.Integer(
        string="Record ID",
        readonly=True,
    )

    record_name = fields.Char(
        string="Record Name",
        readonly=True,
    )

    old_state = fields.Char(
        string="Old Status",
        readonly=True,
    )

    new_state = fields.Char(
        string="New Status",
        readonly=True,
    )

    approval_comment = fields.Text(
        string="Decision Comment",
        readonly=True,
    )

    amount = fields.Monetary(
        string="Amount",
        currency_field="currency_id",
        readonly=True,
    )

    currency_id = fields.Many2one(
        "res.currency",
        string="Currency",
        readonly=True,
    )

    fund_account_id = fields.Many2one(
        "fund.account",
        string="Fund Account",
        readonly=True,
    )

    balance_id = fields.Many2one(
        "fund.balance",
        string="Project / Expense Head",
        readonly=True,
    )

    requisition_id = fields.Many2one(
        "fund.requisition",
        string="Requisition",
        readonly=True,
    )

    bill_id = fields.Many2one(
        "fund.bill",
        string="Bill",
        readonly=True,
    )

    transfer_id = fields.Many2one(
        "fund.transfer",
        string="Transfer",
        readonly=True,
    )

    description = fields.Text(
        string="Description",
        readonly=True,
    )

    company_id = fields.Many2one(
        "res.company",
        string="Company",
        default=lambda self: self.env.company,
        readonly=True,
    )

    @api.model
    def log_action(
        self,
        record,
        action_type,
        description="",
        old_state=False,
        new_state=False,
        amount=0.0,
        approval_comment="",
    ):
        currency_id = False
        fund_account_id = False
        balance_id = False
        requisition_id = False
        bill_id = False
        transfer_id = False

        if "currency_id" in record._fields and record.currency_id:
            currency_id = record.currency_id.id

        if "fund_account_id" in record._fields and record.fund_account_id:
            fund_account_id = record.fund_account_id.id

        if "balance_id" in record._fields and record.balance_id:
            balance_id = record.balance_id.id

        if "source_balance_id" in record._fields and record.source_balance_id:
            balance_id = record.source_balance_id.id

        if record._name == "fund.requisition":
            requisition_id = record.id

        if "requisition_id" in record._fields and record.requisition_id:
            requisition_id = record.requisition_id.id

        if record._name == "fund.bill":
            bill_id = record.id

        if record._name == "fund.transfer":
            transfer_id = record.id

        if not amount and "amount" in record._fields:
            amount = record.amount

        return self.sudo().create(
            {
                "name": f"{action_type} - {record.display_name}",
                "user_id": self.env.user.id,
                "action_type": action_type,
                "model_name": record._name,
                "record_id": record.id,
                "record_name": record.display_name,
                "old_state": old_state or "",
                "new_state": new_state or "",
                "approval_comment": approval_comment or "",
                "amount": amount or 0.0,
                "currency_id": currency_id,
                "fund_account_id": fund_account_id,
                "balance_id": balance_id,
                "requisition_id": requisition_id,
                "bill_id": bill_id,
                "transfer_id": transfer_id,
                "description": description,
                "company_id": self.env.company.id,
            }
        )

    def unlink(self):
        raise ValidationError("Audit logs cannot be deleted.")


class FundAuditMixin(models.AbstractModel):
    _name = "fund.audit.mixin"
    _description = "Fund Audit Mixin"

    def _create_audit_log(
        self,
        action_type,
        description="",
        old_state=False,
        new_state=False,
        amount=0.0,
        approval_comment="",
    ):
        for record in self:
            self.env["fund.audit.log"].log_action(
                record=record,
                action_type=action_type,
                description=description,
                old_state=old_state,
                new_state=new_state,
                amount=amount,
                approval_comment=approval_comment,
            )