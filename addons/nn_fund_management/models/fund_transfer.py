from odoo import api, fields, models
from odoo.exceptions import ValidationError


class FundTransfer(models.Model):
    _name = "fund.transfer"
    _description = "Fund Transfer"
    _inherit = [
        "mail.thread",
        "mail.activity.mixin",
        "fund.audit.mixin",
        "fund.security.mixin",
    ]
    _order = "create_date desc, id desc"
    name = fields.Char(
        string="Transfer Reference",
        default="New",
        readonly=True,
        copy=False,
    )

    source_balance_id = fields.Many2one(
        "fund.balance",
        string="Source Project / Expense Head",
        required=True,
        copy=False,
    )

    destination_balance_id = fields.Many2one(
        "fund.balance",
        string="Destination Project / Expense Head",
        required=True,
        copy=False,
    )

    amount = fields.Monetary(
        string="Transfer Amount",
        currency_field="currency_id",
        required=True,
        copy=False,
    )

    request_date = fields.Date(
        string="Request Date",
        default=fields.Date.context_today,
        required=True,
        copy=False,
    )

    transfer_date = fields.Date(
        string="Transfer Date",
        related="request_date",
        store=True,
        readonly=False,
    )

    date = fields.Date(
        string="Date",
        related="request_date",
        store=True,
        readonly=False,
    )

    requested_by = fields.Many2one(
        "res.users",
        string="Requested By",
        default=lambda self: self.env.user,
        readonly=True,
        copy=False,
    )

    requested_by_id = fields.Many2one(
        "res.users",
        string="Requested By",
        related="requested_by",
        store=True,
        readonly=False,
    )

    reason = fields.Text(
        string="Reason",
        copy=False,
    )

    description = fields.Text(
        string="Description",
        copy=False,
    )

    approval_comment = fields.Text(
        string="Approval Comment",
        copy=False,
    )

    rejection_reason = fields.Text(
        string="Rejection Reason",
        copy=False,
    )

    state = fields.Selection(
        [
            ("draft", "Draft"),
            ("submitted", "Submitted"),
            ("gm_approved", "GM Approved"),
            ("md_approved", "MD Approved"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
            ("cancelled", "Cancelled"),
        ],
        string="Status",
        default="draft",
        required=True,
        copy=False,
    )

    gm_approved_by = fields.Many2one(
        "res.users",
        string="GM Approved By",
        readonly=True,
        copy=False,
    )

    gm_approved_by_id = fields.Many2one(
        "res.users",
        string="GM Approved By",
        related="gm_approved_by",
        store=True,
        readonly=False,
    )

    gm_approved_date = fields.Datetime(
        string="GM Approved Date",
        readonly=True,
        copy=False,
    )

    md_approved_by = fields.Many2one(
        "res.users",
        string="MD Approved By",
        readonly=True,
        copy=False,
    )

    md_approved_by_id = fields.Many2one(
        "res.users",
        string="MD Approved By",
        related="md_approved_by",
        store=True,
        readonly=False,
    )

    md_approved_date = fields.Datetime(
        string="MD Approved Date",
        readonly=True,
        copy=False,
    )

    rejected_by = fields.Many2one(
        "res.users",
        string="Rejected By",
        readonly=True,
        copy=False,
    )

    rejected_by_id = fields.Many2one(
        "res.users",
        string="Rejected By",
        related="rejected_by",
        store=True,
        readonly=False,
    )

    rejected_date = fields.Datetime(
        string="Rejected Date",
        readonly=True,
        copy=False,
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

    active = fields.Boolean(
        string="Active",
        default=True,
    )

    # Compatibility aliases for different XML view field names
    source_project_id = fields.Many2one(
        "fund.balance",
        string="Source Project / Expense Head",
        related="source_balance_id",
        store=True,
        readonly=False,
    )

    destination_project_id = fields.Many2one(
        "fund.balance",
        string="Destination Project / Expense Head",
        related="destination_balance_id",
        store=True,
        readonly=False,
    )

    from_balance_id = fields.Many2one(
        "fund.balance",
        string="From Project / Expense Head",
        related="source_balance_id",
        store=True,
        readonly=False,
    )

    to_balance_id = fields.Many2one(
        "fund.balance",
        string="To Project / Expense Head",
        related="destination_balance_id",
        store=True,
        readonly=False,
    )

    transfer_amount = fields.Monetary(
        string="Transfer Amount",
        currency_field="currency_id",
        related="amount",
        store=True,
        readonly=False,
    )

    @api.model_create_multi
    def create(self, vals_list):
        records = super().create(vals_list)

        for record in records:
            if record.name == "New":
                sequence_name = self.env["ir.sequence"].next_by_code("fund.transfer")
                record.name = sequence_name or f"TRANSFER-{record.id:04d}"

        return records

    @api.onchange("source_balance_id")
    def _onchange_source_balance_id(self):
        for record in self:
            if record.source_balance_id and "currency_id" in record.source_balance_id._fields:
                record.currency_id = record.source_balance_id.currency_id

    @api.constrains("source_balance_id", "destination_balance_id")
    def _check_source_destination(self):
        for record in self:
            if record.source_balance_id and record.destination_balance_id:
                if record.source_balance_id == record.destination_balance_id:
                    raise ValidationError(
                        "Source and destination project / expense head cannot be the same."
                    )

    @api.constrains("amount")
    def _check_amount(self):
        for record in self:
            if record.amount <= 0:
                raise ValidationError("Transfer amount must be greater than zero.")

    def _get_source_available_amount(self):
        self.ensure_one()

        possible_fields = [
            "available_fund",
            "available_amount",
            "available_balance",
            "current_balance",
            "remaining_balance",
        ]

        for field_name in possible_fields:
            if field_name in self.source_balance_id._fields:
                return self.source_balance_id[field_name] or 0.0

        return False

    def _validate_transfer_amount(self):
        for record in self:
            if record.amount <= 0:
                raise ValidationError("Transfer amount must be greater than zero.")

            if record.source_balance_id == record.destination_balance_id:
                raise ValidationError(
                    "Source and destination project / expense head cannot be the same."
                )

            available_amount = record._get_source_available_amount()

            if available_amount is not False and record.amount > available_amount:
                raise ValidationError(
                    "Transfer amount cannot be greater than the available fund of the source project / expense head."
                )

    def _safe_add_value(self, target_record, possible_fields, amount):
        for field_name in possible_fields:
            if field_name in target_record._fields:
                try:
                    target_record.sudo().write({
                        field_name: (target_record[field_name] or 0.0) + amount
                    })
                    return True
                except Exception:
                    pass
        return False

    def _safe_subtract_value(self, target_record, possible_fields, amount):
        for field_name in possible_fields:
            if field_name in target_record._fields:
                try:
                    target_record.sudo().write({
                        field_name: max((target_record[field_name] or 0.0) - amount, 0.0)
                    })
                    return True
                except Exception:
                    pass
        return False

    def _hold_transfer_amount(self):
        for record in self:
            record._safe_add_value(
                record.source_balance_id,
                [
                    "transfer_hold",
                    "amount_on_hold",
                    "held_amount",
                    "on_hold_amount",
                    "total_hold",
                ],
                record.amount,
            )

    def _release_transfer_hold(self):
        for record in self:
            record._safe_subtract_value(
                record.source_balance_id,
                [
                    "transfer_hold",
                    "amount_on_hold",
                    "held_amount",
                    "on_hold_amount",
                    "total_hold",
                ],
                record.amount,
            )

    def _apply_transfer(self):
        for record in self:
            record._safe_subtract_value(
                record.source_balance_id,
                [
                    "available_fund",
                    "available_amount",
                    "available_balance",
                    "current_balance",
                ],
                record.amount,
            )

            record._safe_add_value(
                record.source_balance_id,
                [
                    "outgoing_transfer",
                    "outgoing_transfers",
                    "total_outgoing_transfer",
                    "total_transferred_out",
                ],
                record.amount,
            )

            record._safe_add_value(
                record.destination_balance_id,
                [
                    "incoming_transfer",
                    "incoming_transfers",
                    "total_incoming_transfer",
                    "total_transferred_in",
                ],
                record.amount,
            )

            record._safe_add_value(
                record.destination_balance_id,
                [
                    "available_fund",
                    "available_amount",
                    "available_balance",
                    "current_balance",
                ],
                record.amount,
            )

    def _create_audit_log(self, action_type, old_state=False, new_state=False):
        try:
            AuditLog = self.env["fund.audit.log"]
        except KeyError:
            return

        audit_fields = AuditLog._fields

        for record in self:
            vals = {}

            if "name" in audit_fields:
                vals["name"] = f"{record.name} - {action_type}"

            if "action_type" in audit_fields:
                vals["action_type"] = action_type

            if "old_state" in audit_fields:
                vals["old_state"] = old_state or ""

            if "new_state" in audit_fields:
                vals["new_state"] = new_state or record.state

            if "amount" in audit_fields:
                vals["amount"] = record.amount

            if "user_id" in audit_fields:
                vals["user_id"] = self.env.user.id

            if "company_id" in audit_fields:
                vals["company_id"] = record.company_id.id

            if "transfer_id" in audit_fields:
                vals["transfer_id"] = record.id

            if "description" in audit_fields:
                vals["description"] = (
                    f"Fund transfer {record.name}: {action_type}. "
                    f"Source: {record.source_balance_id.display_name}. "
                    f"Destination: {record.destination_balance_id.display_name}. "
                    f"Amount: {record.amount}."
                )

            try:
                AuditLog.create(vals)
            except Exception:
                pass

    def action_submit(self):
        for record in self:
            if record.state != "draft":
                raise ValidationError("Only draft transfers can be submitted.")

            record._validate_transfer_amount()

            old_state = record.state
            record._hold_transfer_amount()
            record.state = "submitted"
            record._create_audit_log("submitted", old_state, record.state)

    def action_gm_approve(self):
        for record in self:
            if record.state != "submitted":
                raise ValidationError("Only submitted transfers can be approved by GM.")

            old_state = record.state
            record.write({
                "state": "gm_approved",
                "gm_approved_by": self.env.user.id,
                "gm_approved_date": fields.Datetime.now(),
            })
            record._create_audit_log("gm_approved", old_state, record.state)

    def action_md_approve(self):
        for record in self:
            if record.state != "gm_approved":
                raise ValidationError("Only GM approved transfers can be approved by MD.")

            record._validate_transfer_amount()

            old_state = record.state
            record._release_transfer_hold()
            record._apply_transfer()

            record.write({
                "state": "md_approved",
                "md_approved_by": self.env.user.id,
                "md_approved_date": fields.Datetime.now(),
            })
            record._create_audit_log("md_approved", old_state, record.state)

    def action_reject(self):
        for record in self:
            if record.state not in ["submitted", "gm_approved"]:
                raise ValidationError("Only submitted or GM approved transfers can be rejected.")

            old_state = record.state
            record._release_transfer_hold()
            record.write({
                "state": "rejected",
                "rejected_by": self.env.user.id,
                "rejected_date": fields.Datetime.now(),
            })
            record._create_audit_log("rejected", old_state, record.state)

    def action_cancel(self):
        for record in self:
            if record.state not in ["draft", "submitted"]:
                raise ValidationError("Only draft or submitted transfers can be cancelled.")

            old_state = record.state

            if record.state == "submitted":
                record._release_transfer_hold()

            record.state = "cancelled"
            record._create_audit_log("cancelled", old_state, record.state)

    def action_reset_to_draft(self):
        for record in self:
            if record.state not in ["rejected", "cancelled"]:
                raise ValidationError("Only rejected or cancelled transfers can be reset to draft.")

            old_state = record.state
            record.write({
                "state": "draft",
                "gm_approved_by": False,
                "gm_approved_date": False,
                "md_approved_by": False,
                "md_approved_date": False,
                "rejected_by": False,
                "rejected_date": False,
            })
            record._create_audit_log("reset_to_draft", old_state, record.state)

    # Button aliases for XML compatibility
    def button_submit(self):
        return self.action_submit()

    def button_gm_approve(self):
        return self.action_gm_approve()

    def button_md_approve(self):
        return self.action_md_approve()

    def button_reject(self):
        return self.action_reject()

    def button_cancel(self):
        return self.action_cancel()

    def button_reset_to_draft(self):
        return self.action_reset_to_draft()

    def action_approve_gm(self):
        return self.action_gm_approve()

    def action_approve_md(self):
        return self.action_md_approve()

    def action_approve(self):
        return self.action_md_approve()

    def unlink(self):
        for record in self:
            if record.state not in ["draft", "cancelled"]:
                raise ValidationError("Only draft or cancelled transfers can be deleted.")
        return super().unlink()