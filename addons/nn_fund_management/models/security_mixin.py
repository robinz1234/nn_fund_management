from odoo import fields, models
from odoo.exceptions import AccessError


class FundSecurityMixin(models.AbstractModel):
    _name = "fund.security.mixin"
    _description = "Fund Security and Notification Mixin"

    def _is_fund_manager(self):
        return self.env.user.has_group("nn_fund_management.group_fund_manager")

    def _check_has_any_group(self, group_xml_ids, message):
        if self._is_fund_manager():
            return True

        for group_xml_id in group_xml_ids:
            if self.env.user.has_group(group_xml_id):
                return True

        raise AccessError(message)

    def _check_finance_or_manager(self, action_name="perform this action"):
        return self._check_has_any_group(
            ["nn_fund_management.group_finance_user"],
            f"Only a Finance User or Fund Manager can {action_name}.",
        )

    def _check_gm_or_manager(self):
        return self._check_has_any_group(
            ["nn_fund_management.group_gm_approver"],
            "Only a GM Approver or Fund Manager can approve at GM level.",
        )

    def _check_md_or_manager(self):
        return self._check_has_any_group(
            ["nn_fund_management.group_md_approver"],
            "Only an MD Approver or Fund Manager can approve at MD level.",
        )

    def _check_not_own_request(self, user_field="requested_by"):
        if self._is_fund_manager():
            return True

        for record in self:
            if user_field in record._fields and record[user_field] == self.env.user:
                raise AccessError(
                    "You cannot approve or reject your own request unless you are specially authorized as Fund Manager."
                )

        return True

    def _get_users_from_group(self, group_xml_id):
        group = self.env.ref(group_xml_id, raise_if_not_found=False)
        if not group:
            return self.env["res.users"]

        return group.users.filtered(lambda user: user.active)

    def _schedule_activity_for_group(self, group_xml_id, summary, note):
        activity_type = self.env.ref("mail.mail_activity_data_todo", raise_if_not_found=False)
        if not activity_type:
            return False

        users = self._get_users_from_group(group_xml_id)

        for record in self:
            for user in users:
                record.activity_schedule(
                    activity_type_id=activity_type.id,
                    summary=summary,
                    note=note,
                    user_id=user.id,
                    date_deadline=fields.Date.context_today(record),
                )

        return True

    def _mark_user_activities_done(self, feedback):
        activity_type = self.env.ref("mail.mail_activity_data_todo", raise_if_not_found=False)
        if not activity_type:
            return False

        for record in self:
            activities = self.env["mail.activity"].search(
                [
                    ("res_model", "=", record._name),
                    ("res_id", "=", record.id),
                    ("activity_type_id", "=", activity_type.id),
                    ("user_id", "=", self.env.user.id),
                ]
            )

            if activities:
                activities.action_feedback(feedback=feedback)

        return True

    def _notify_requester(self, summary, note, user_field="requested_by"):
        activity_type = self.env.ref("mail.mail_activity_data_todo", raise_if_not_found=False)
        if not activity_type:
            return False

        for record in self:
            if user_field not in record._fields or not record[user_field]:
                continue

            record.activity_schedule(
                activity_type_id=activity_type.id,
                summary=summary,
                note=note,
                user_id=record[user_field].id,
                date_deadline=fields.Date.context_today(record),
            )

        return True