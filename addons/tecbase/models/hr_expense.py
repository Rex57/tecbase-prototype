from odoo import fields, models


class HrExpense(models.Model):
    _inherit = "hr.expense"

    product_id = fields.Many2one(string="Category")  # the prototype's word, in every view, filter and report (run 8 F10)


class HrExpenseSplit(models.TransientModel):
    _inherit = "hr.expense.split"

    product_id = fields.Many2one(string="Category")


class HrExpenseSplitWizard(models.TransientModel):
    _inherit = "hr.expense.split.wizard"

    # Odoo reads both with all rights, so an onchange gave any user the amount of any expense (run 8 F31).
    # The currency too: its read puts the whole expense in the cache, and the amount then comes from there without a check.
    total_amount_currency_original = fields.Monetary(related_sudo=False)
    currency_id = fields.Many2one(related_sudo=False)
