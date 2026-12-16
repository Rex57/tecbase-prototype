from odoo import fields, models


class HrExpense(models.Model):
    _inherit = "hr.expense"

    product_id = fields.Many2one(string="Category")  # the prototype's word, in every view, filter and report (run 8 F10)


class HrExpenseSplit(models.TransientModel):
    _inherit = "hr.expense.split"

    product_id = fields.Many2one(string="Category")
