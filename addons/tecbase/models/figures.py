"""The figure cards above the screens (run 8a D5, run 8 D8; the definitions: "Figure definitions" in the spec of each run).

tecbase_figures(domain) of a model gives the cards for the records of the screen's search, read with the user's own rights:
[{"key", "label", "value", "note", "tone"}], the value as text. A figure that the user may not read has no card.

tecbase_panels(domain, page) of a report model gives the panels of its Dashboard view (run 8b D4), read with the user's own rights:
[{"key", "kind", "title", "wide", "rows"}], kind "bars" or "columns" with rows [{"label", "value", "text"}], "lines" with rows
[{"label", "text"}], "table" with "columns" [{"label", "numeric"}] and rows [[text]].
"""

from collections import defaultdict
from datetime import UTC, datetime, time
from statistics import median

from dateutil.relativedelta import relativedelta

from odoo import api, fields, models
from odoo.fields import Domain
from odoo.tools import format_date, format_list, format_time, formatLang
from odoo.tools.date_utils import parse_date
from odoo.tools.misc import get_lang

NO_VALUE = "—"


def card(key, label, value, note="", tone=False):
    return {"key": key, "label": label, "value": value, "note": note, "tone": tone}


def count(n, one, many):
    """A number in a translated text ("%s order", "%s orders")."""
    return (one if n == 1 else many) % n


def money(env, amount):
    return env.company.currency_id.format(amount or 0)


def percent(part, whole):
    return f"{part / whole:.0%}" if whole else NO_VALUE


def day_start(env, day):
    """The moment the user's day starts, as the database keeps times (UTC)."""
    return datetime.combine(day, time.min, env.tz).astimezone(UTC).replace(tzinfo=None)


def day_and_time(env, moment):
    """"10:05 AM" of today, "Mar 9, 10:05 AM" of an earlier day, in the user's time zone."""
    day = fields.Datetime.context_timestamp(env.user, moment).date()
    text = format_time(env, moment, tz=str(env.tz), time_format="short")
    return text if day == fields.Date.context_today(env.user) else f"{format_date(env, day, date_format='MMM d')}, {text}"


def converted(env, amounts):
    """The sum of (currency, amount) in the active company's currency, at its rate of today, as the totals of Odoo's lists (run 8 F26)."""
    totals = defaultdict(float)
    for currency, amount in amounts:
        totals[currency] += amount
    today = fields.Date.context_today(env.user)
    return sum(currency._convert(amount, env.company.currency_id, env.company, today) for currency, amount in totals.items())


def sees_stock_value(env):
    """Who may read Odoo's value of stock (stock_account's field groups): the Inventory card and the stock page show it only to them."""
    Quant = env["stock.quant"]
    return Quant.has_field_access(Quant._fields["value"], "read")


def stock_values(env, domain, groupby=()):
    """{group: (quantity, value)} of the quants of the search that Odoo values: in a valued location, owned by their company or by no one (not
    a vendor's consignment). The value is the quantity x the cost Odoo keeps on the product, or on its lot, in each company's own costs; in
    the active company's currency. One grouped read per company, with the user's rights."""
    found = defaultdict(lambda: [0, []])
    for company in env.companies:
        for *group, product, lot, quantity in env["stock.quant"].with_context(allowed_company_ids=company.ids)._read_group(
            Domain(domain) & Domain("location_id.is_valued", "=", True) & Domain("company_id", "=", company.id)
            & Domain("owner_id", "in", (False, company.partner_id.id)), [*groupby, "product_id", "lot_id"], ["quantity:sum"],
        ):
            found[tuple(group)][0] += quantity
            found[tuple(group)][1].append((company.currency_id, quantity * (lot if product.lot_valuated else product).standard_price))
    return {group: (quantity, converted(env, pairs)) for group, (quantity, pairs) in found.items()}


def month_domain(model, domain, field, month):
    """The search's records of one month: a date field by its dates, a time field from the start of the user's first day (review F12)."""
    start, end = month, month + relativedelta(months=1)
    if model._fields[field].type == "datetime":
        start, end = day_start(model.env, start), day_start(model.env, end)
    return Domain(domain) & Domain(field, ">=", start) & Domain(field, "<", end)


def panel(key, kind, title, rows, wide=False):
    return {"key": key, "kind": kind, "title": title, "wide": wide, "rows": rows}


def number(env, value):
    """A number without its decimals when it has none."""
    return formatLang(env, value, digits=0 if value == int(value) else 2)


def numbers(env, found, limit=None, text=None, biggest=True):
    """The rows of a bars panel from [(group, number)], the biggest first (or in the groups' order); the text of a number without its decimals
    when it has none."""
    rows = (sorted(found, key=lambda row: -row[1]) if biggest else found)[:limit]
    text = text or (lambda value: number(env, value))
    return [{"label": group.display_name if group else env._("None"), "value": value, "text": text(value)} for group, value in rows]


def amounts(env, found, limit=None):
    """The rows of a bars panel from [(group, currency, amount)]: each group's amount in the active company's currency, the biggest first."""
    sums = defaultdict(list)
    for group, currency, amount in found:
        sums[group].append((currency, amount))
    return numbers(env, [(group, converted(env, pairs)) for group, pairs in sums.items()], limit, lambda value: money(env, value))


def amount_bars(model, domain, groupby, measure, limit, currency="currency_id"):
    """A bars panel of amounts: each group's measure in the active company's currency, as many rows as the prototype's panel (review F12)."""
    return amounts(model.env, model._read_group(domain, [groupby, currency], [measure]), limit)


def search_day(model, field, condition):
    """The user's day of a bound of the search on a date or a time (an end before a moment: the day before it), or None when it is no date."""
    try:
        moment = fields.Datetime.to_datetime(condition.value)
    except (TypeError, ValueError):
        try:  # a relative date of Odoo's searches ("-365d", "today -12m", review F14): "today ..." gives a day, another a moment (UTC)
            moment = parse_date(condition.value, model.env)
        except (TypeError, ValueError):
            return None
        if not isinstance(moment, datetime):
            return moment - relativedelta(days=1) if condition.operator == "<" else moment
    if not isinstance(moment, datetime):
        return None
    if condition.operator == "<":
        moment -= relativedelta(seconds=1)
    return (fields.Datetime.context_timestamp(model, moment) if model._fields[field].type == "datetime" else moment).date()


def by_month(model, domain, field, measure, currency="currency_id", period="month"):
    """The rows of a columns panel: the measure of each month (or day) of the search's dates, or of the last 12 months (7 days) when it has no
    date (run 8b D-f); a month (day) without records has 0 (review F7), and no record at all gives no row (the empty state).
    An amount in the currency of each row's currency field; with currency None, a number (a count, a quantity) or an amount of :sum_currency."""
    env = model.env
    today = fields.Date.context_today(model)
    step = relativedelta(days=1) if period == "day" else relativedelta(months=1)
    starts, ends = [], []
    for condition in Domain(domain).iter_conditions():
        if condition.field_expr == field and condition.operator in (">", ">=", "<", "<=") and (day := search_day(model, field, condition)):
            (starts if condition.operator in (">", ">=") else ends).append(day)
    if not any(condition.field_expr == field for condition in Domain(domain).iter_conditions()):
        starts = [today - relativedelta(days=6) if period == "day" else today.replace(day=1) - relativedelta(months=11)]
        domain = Domain(domain) & Domain(field, ">=", day_start(env, starts[0]))
    sums = defaultdict(list)
    for month, *found in model._read_group(domain, [f"{field}:{period}", *([currency] if currency else [])], [measure]):
        sums[month.date() if isinstance(month, datetime) else month].append(found)
    if not sums:
        return []
    first, last = max(starts, default=min(sums)), min(ends, default=max(max(sums), today))
    months = set(sums)
    month = first.replace(day=1) if period == "month" else first
    while month <= last:  # shortcut: a search of a year by day gives 365 columns; group by week or month when such searches matter
        months.add(month)
        month += step
    months = sorted(months)
    label = {"month": "MMM", "day": "d MMM"}[period] + ("" if months[-1] < months[0] + relativedelta(years=1) else " yyyy")  # Jan of two years apart
    values = [(month, (converted(env, sums[month]) if currency else sums[month][0][0]) if month in sums else 0) for month in months]
    text = money if currency or measure.endswith(":sum_currency") else number
    return [{"label": format_date(env, month, date_format=label), "value": value, "text": text(env, value)} for month, value in values]


class CrmLead(models.Model):
    _inherit = "crm.lead"

    @api.model
    def tecbase_figures(self, domain, page=None):
        """The cards of the pipeline; with a page, those of that report (run 8b T-3: Pipeline and Leads of CRM / Reporting)."""
        if page:
            return {"pipeline": self._tecbase_pipeline, "leads": self._tecbase_leads}[page](domain)
        _ = self.env._
        today = fields.Date.context_today(self)
        month = today.replace(day=1)
        shown = Domain(domain) & Domain("type", "=", "opportunity")
        opened = shown & Domain("won_status", "=", "pending") & Domain("active", "=", True)
        this_month = month_domain(self, opened, "date_deadline", month)
        [[revenue, n]] = self._read_group(opened, [], ["expected_revenue:sum_currency", "__count"])
        [[expected]] = self._read_group(this_month, [], ["prorated_revenue:sum_currency"])
        closed = shown & Domain("won_status", "in", ("won", "lost")) & Domain("date_closed", ">=", day_start(self.env, today - relativedelta(days=90)))
        closed = dict(self.with_context(active_test=False)._read_group(closed, ["won_status"], ["__count"]))  # Odoo archives a lost one
        won = closed.get("won", 0)
        overdue = self.env["mail.activity"].search_count([("res_model", "=", self._name), ("res_id", "in", self.search(shown).ids), ("date_deadline", "<", today)])
        return [
            card("open", _("Open pipeline"), money(self.env, revenue), count(n, _("%s opportunity"), _("%s opportunities"))),
            card("expected", _("Expected this month"), money(self.env, expected), _("Weighted by chance")),
            card("win_rate", _("Win rate"), percent(won, sum(closed.values())), _("Last 90 days"), bool(closed) and "good"),
            card("overdue", _("Overdue activities"), str(overdue), _("Need a follow-up"), overdue > 0 and "bad"),
        ]

    def _tecbase_pipeline(self, domain):
        _ = self.env._
        today = fields.Date.context_today(self)
        [[n, revenue]] = self._read_group(domain, [], ["__count", "expected_revenue:sum_currency"])
        closed = Domain(domain) & Domain("won_status", "in", ("won", "lost")) & Domain("date_closed", ">=", day_start(self.env, today - relativedelta(days=90)))
        [[days]] = self.with_context(active_test=False)._read_group(closed, [], ["day_close:array_agg"])  # Odoo archives a lost one
        days = median(days) if days else None
        return [
            card("opportunities", _("Opportunities"), str(n)),
            card("expected", _("Expected revenue"), money(self.env, revenue)),
            card("average", _("Average deal"), money(self.env, revenue / n) if n else NO_VALUE),
            card("days", _("Days to close"), formatLang(self.env, days, digits=0 if days == int(days) else 1) if days is not None else NO_VALUE, _("Median, last 90 days")),
        ]

    def _tecbase_leads(self, domain):
        _ = self.env._
        today = fields.Date.context_today(self)
        month = today.replace(day=1)
        this_month = month_domain(self, domain, "create_date", month)
        [[n, opportunities]] = self._read_group(domain, [], ["__count", "date_conversion:count"])
        lost = self._read_group(Domain(domain) & Domain("won_status", "=", "lost"), ["lost_reason_id"], ["__count"], order="__count desc")
        reasons = [reason for reason, _n in lost if reason]
        return [
            card("new", _("New leads"), str(self.search_count(this_month)), format_date(self.env, today, date_format="LLLL")),
            card("converted", _("Converted"), percent(opportunities, n), _("To opportunity")),
            card("lost", _("Lost"), str(sum(k for _reason, k in lost)), _("Mostly %s", reasons[0].display_name) if reasons else ""),
        ]

    @api.model
    def tecbase_panels(self, domain, page):
        _ = self.env._
        return {
            "pipeline": lambda: [
                panel("stage", "bars", _("Expected revenue by stage"), numbers(  # the stages in their order, as the prototype
                    self.env, self._read_group(domain, ["stage_id"], ["expected_revenue:sum_currency"]), text=lambda value: money(self.env, value), biggest=False,
                )),
                panel("source", "bars", _("Opportunities by source"), numbers(self.env, self._read_group(domain, ["source_id"], ["__count"]), 5)),
                panel("won", "columns", _("Won revenue by month"), by_month(
                    self, Domain(domain) & Domain("won_status", "=", "won"), "date_closed", "expected_revenue:sum_currency", currency=None,
                ), wide=True),
            ],
            "leads": lambda: [
                panel("month", "columns", _("Leads by month"), by_month(self, domain, "create_date", "__count", currency=None)),
                panel("source", "bars", _("Conversion by source"), numbers(self.env, [
                    (source, opportunities / n) for source, n, opportunities in self._read_group(domain, ["source_id"], ["__count", "date_conversion:count"])
                ], 5, lambda value: f"{value:.0%}")),
            ],
        }[page]()


class CrmActivityReport(models.Model):
    """CRM / Reporting / Activities (run 8b T-3): the activities done, of the search; those still to do, of the leads the user may read."""

    _inherit = "crm.activity.report"

    @api.model
    def tecbase_figures(self, domain):
        _ = self.env._
        today = fields.Date.context_today(self)
        month = today.replace(day=1)
        this_month = month_domain(self, domain, "date", month)
        [[done]] = self._read_group(this_month, [], ["__count"])
        Activity = self.env["mail.activity"]  # its search keeps the activities of the leads the user may read
        overdue = Activity.search_count([("res_model", "=", "crm.lead"), ("date_deadline", "<", today)])
        planned = Activity.search_count([("res_model", "=", "crm.lead"), ("date_deadline", ">=", today)])
        return [
            card("done", _("Done this month"), str(done)),
            card("overdue", _("Overdue"), str(overdue), tone=overdue > 0 and "bad"),
            card("planned", _("Planned"), str(planned)),
        ]

    @api.model
    def tecbase_panels(self, domain, page):
        _ = self.env._

        def bars(groupby):
            return numbers(self.env, self._read_group(domain, [groupby], ["__count"]), 5)

        return {
            "activities": lambda: [
                panel("person", "bars", _("Done by person"), bars("author_id")),
                panel("type", "bars", _("By type"), bars("mail_activity_type_id")),
            ],
        }[page]()


class ResPartner(models.Model):
    _inherit = "res.partner"

    @api.model
    def tecbase_figures(self, domain):
        _ = self.env._
        today = fields.Date.context_today(self)
        year = today.replace(month=1, day=1)
        shown = self._search(domain)
        new = self.search_count(Domain(domain) & Domain("create_date", ">=", day_start(self.env, today.replace(day=1))))
        cards = [card("customers", _("Customers"), str(self.search_count(domain)), _("%s new this month", new))]

        Order = self.env["sale.order"]
        if Order.has_access("read"):
            # An order of a company's contact person is the company's, as in Odoo's sales report.
            customer = "partner_id.commercial_partner_id"
            confirmed = Domain("state", "=", "sale") & (Domain("partner_id", "in", shown) | Domain(customer, "in", shown))
            orders = [n for _customer, n in Order._read_group(confirmed, [customer], ["__count"])]
            this_year = Domain("date_order", ">=", day_start(self.env, year)) & Domain("date_order", "<", day_start(self.env, year + relativedelta(years=1)))
            [[sales]] = Order._read_group(confirmed & this_year, [], ["amount_untaxed:sum_currency"])
            cards += [
                card("repeat", _("Repeat rate"), percent(sum(n > 1 for n in orders), len(orders)), _("Bought more than once")),
                card("sales", _("Sales this year"), money(self.env, sales)),
            ]
        if self.has_field_access(self._fields["credit"], "read"):
            # The rule of Odoo's own figure (res.partner, credit), in one query for all the contacts.
            books = Domain("company_id", "child_of", self.env.company.root_id.id)
            [[owed]] = self.env["account.move.line"]._read_group(books & Domain([
                ("partner_id", "in", shown), ("parent_state", "=", "posted"), ("account_type", "=", "asset_receivable"), ("reconciled", "=", False),
            ]), [], ["amount_residual:sum"])
            overdue = self.env["account.move"].search_count(books & Domain([
                ("commercial_partner_id", "in", shown), ("move_type", "=", "out_invoice"), ("state", "=", "posted"),
                ("payment_state", "in", ("not_paid", "partial")), ("invoice_date_due", "<", today),
            ]))
            cards.append(card("owed", _("Owed to you"), money(self.env, owed), _("%s overdue", overdue), overdue > 0 and "warn"))
        return cards


def drawer_cash(sessions):
    """{session: the cash in its drawer}: Odoo's expected cash at the closing (pos.session, get_closing_control_data), in the till's currency:
    the session's statement, which gets the sales only then, and their cash."""
    paid = dict(sessions.env["pos.payment"]._read_group([
        ("session_id", "in", sessions.ids), ("payment_method_id.type", "=", "cash"),
        ("pos_order_id.state", "in", ("paid", "done")), ("pos_order_id.account_move", "=", False),
    ], ["session_id"], ["amount:sum"]))
    return {session: session.bank_statement_id.balance_end + paid.get(session, 0) for session in sessions}


def cashiers(session):
    """Who runs the till: the employees who logged in at it, or the user who opened it. The names only, so without the right to read them."""
    session = session.sudo()
    employees = "logged_employee_ids" in session._fields and session.logged_employee_ids  # the module pos_hr
    return format_list(session.env, employees.mapped("name")) if employees else session.user_id.name


class AccountJournal(models.Model):
    """The Invoicing Dashboard (run 8 D8): the figures of the active companies' books, whatever the filter on the journals."""

    _inherit = "account.journal"

    def _tecbase_accounting(self):
        """Who sees the Dashboard: the rule of Odoo's own figures (get_account_dashboard_kpis)."""
        return self.env.user.has_groups("account.group_account_basic,account.group_account_readonly")

    def _tecbase_total(self, model, domain, field):
        """The sum of a field in the currency of each company, in the active company's currency. Odoo's access rules leave the active companies."""
        rows = self.env[model]._read_group(domain, ["company_id"], [f"{field}:sum"])
        return converted(self.env, [(company.currency_id, amount) for company, amount in rows])

    def _tecbase_overdue(self):
        """The records behind Odoo's "Late" on the sales journals' cards (run 8 D16): for the card, the To do line and what it opens. A plain
        list: the browser gets it in an action."""
        return [("journal_id.type", "=", "sale"), ("move_type", "in", self.env["account.move"].get_invoice_types(include_receipts=True)), ("state", "=", "posted"),
                ("payment_state", "in", ["not_paid", "partial"]), ("invoice_date_due", "<", fields.Date.to_string(fields.Date.context_today(self)))]

    @api.model
    def tecbase_figures(self, domain):
        if not self._tecbase_accounting():
            return []
        _ = self.env._
        today = fields.Date.context_today(self)
        month = today.replace(day=1)
        week = today - relativedelta(days=(today.isoweekday() - int(get_lang(self.env).week_start)) % 7)

        def entries(*terms, field="balance"):
            return self._tecbase_total("account.move.line", [("parent_state", "=", "posted"), *terms], field)

        def still_open(account_type, *terms):
            """What is not paid yet; an open credit note or payment takes its amount off, as in Odoo's journal cards."""
            return entries(("account_type", "=", account_type), ("reconciled", "=", False), *terms, field="amount_residual")

        receivable = still_open("asset_receivable")
        overdue = self._tecbase_total("account.move", self._tecbase_overdue(), "amount_residual_signed")
        payable = -still_open("liability_payable")
        due = -still_open("liability_payable", ("date_maturity", ">=", week), ("date_maturity", "<", week + relativedelta(days=7)))
        profit = -entries(("account_id.internal_group", "in", ("income", "expense")), ("date", ">=", month), ("date", "<", month + relativedelta(months=1)))
        return [
            card("cash", _("Cash"), money(self.env, entries(("account_type", "=", "asset_cash"))), _("Bank and cash")),
            card("receivable", _("Receivable"), money(self.env, receivable), _("%s overdue", money(self.env, overdue)), overdue > 0 and "warn"),
            card("payable", _("Payable"), money(self.env, payable), _("%s due this week", money(self.env, due))),
            card("profit", _("Net profit"), money(self.env, profit), format_date(self.env, today, date_format="LLLL"), profit and ("good" if profit > 0 else "bad")),
        ]

    @api.model
    def tecbase_todo(self):
        """The To do strip: [{"key", "label", "note", "action"}], a line only when there is something to do; its action opens what it counts."""
        if not self._tecbase_accounting():
            return []
        _ = self.env._
        drafts = [("move_type", "=", "out_invoice"), ("state", "=", "draft")]
        overdue = self._tecbase_overdue()

        def line(key, label, note, domain, **context):
            action = self.env["ir.actions.act_window"]._for_xml_id("account.action_move_out_invoice")
            return {"key": key, "label": label, "note": note, "action": {**action, "domain": domain, "context": {"default_move_type": "out_invoice", **context}}}

        lines = []
        if n := self.env["account.move"].search_count(drafts):
            lines.append(line("check", count(n, _("%s invoice to check"), _("%s invoices to check")), "", drafts))
        # A customer with only a late credit note has nothing to pay.
        if late := self.env["account.move"]._read_group([*overdue, ("move_type", "!=", "out_refund")], ["commercial_partner_id"]):
            note = _("%s overdue", money(self.env, self._tecbase_total("account.move", overdue, "amount_residual_signed")))
            label = count(len(late), _("%s customer to follow up"), _("%s customers to follow up"))
            lines.append(line("follow_up", label, note, overdue, group_by=["commercial_partner_id"]))
        return lines


class HrExpense(models.Model):
    _inherit = "hr.expense"

    @api.model
    def tecbase_figures(self, domain, page=None):
        """Odoo's own three amounts (run 8 D9); each key is the name of the filter that a click sets. Always all of the user's own expenses (D17):
        not the search, and not those of the people under a manager, which Odoo adds. With the page "analysis": Expenses Analysis (run 8b T-6)."""
        if page:
            return {"analysis": self._tecbase_analysis}[page](domain)
        own = [("employee_id", "in", self.env.user.employee_ids.ids)]
        return [card(key, figure["description"], money(self.env, figure["amount"])) for key, figure in self.get_expense_dashboard(own).items()]

    def _tecbase_total(self, domain):
        return converted(self.env, self._read_group(domain, ["company_currency_id"], ["total_amount:sum"]))

    def _tecbase_analysis(self, domain):
        """The search's expenses, as the user may read them: this month, those waiting for approval (their number: Odoo has no expense report, D5),
        and the average of one."""
        _ = self.env._
        today = fields.Date.context_today(self)
        month = today.replace(day=1)
        waiting = Domain(domain) & Domain("state", "=", "submitted")
        [[n]] = self._read_group(domain, [], ["__count"])
        [[submitted]] = self._read_group(waiting, [], ["__count"])
        return [
            card("month", format_date(self.env, today, date_format="LLLL"), money(self.env, self._tecbase_total(month_domain(self, domain, "date", month)))),
            card("waiting", _("Waiting approval"), money(self.env, self._tecbase_total(waiting)), count(submitted, _("%s expense"), _("%s expenses")), submitted > 0 and "warn"),
            card("average", _("Average claim"), money(self.env, self._tecbase_total(domain) / n) if n else NO_VALUE),
        ]

    @api.model
    def tecbase_panels(self, domain, page):
        _ = self.env._

        return {
            "analysis": lambda: [
                panel("category", "bars", _("By category"), amount_bars(self, domain, "product_id", "total_amount:sum", 7, currency="company_currency_id")),
                panel("employee", "bars", _("By employee"), amount_bars(self, domain, "employee_id", "total_amount:sum", 3, currency="company_currency_id")),
            ],
        }[page]()


class PosConfig(models.Model):
    _inherit = "pos.config"

    @api.model
    def tecbase_figures(self, domain):
        _ = self.env._
        today = fields.Date.context_today(self)
        tills = self.search(domain)
        sessions = self.env["pos.session"].search([("config_id", "in", tills.ids), ("state", "!=", "closed")])
        sold = self.env["pos.order"]._read_group([
            ("config_id", "in", tills.ids), ("state", "in", ("paid", "done")),
            ("date_order", ">=", day_start(self.env, today)), ("date_order", "<", day_start(self.env, today + relativedelta(days=1))),
        ], ["config_id", "is_refund"], ["amount_total:sum", "__count"])
        sales = converted(self.env, [(till.currency_id, amount) for till, _refund, amount, _n in sold])
        orders = sum(n for _till, refund, _amount, n in sold if not refund)
        cash = converted(self.env, [(session.config_id.currency_id, amount) for session, amount in drawer_cash(sessions).items()])

        if len(tills) == 1:
            since = sessions[:1].start_at
            session = _("Open") if sessions else _("Closed")
            note = _("Since %(time)s, %(cashier)s", time=day_and_time(self.env, since), cashier=cashiers(sessions[:1])) if since else ""
        else:
            session, note = _("%(open)s of %(all)s open", open=len(sessions.config_id), all=len(tills)), ""
        return [
            card("today", _("Today"), money(self.env, sales), count(orders, _("%s order"), _("%s orders")), "good"),
            card("session", _("Session"), session, note),
            card("cash", _("Cash in drawer"), money(self.env, cash)),
            card("basket", _("Average basket"), money(self.env, sales / orders) if orders else NO_VALUE),
        ]

    @api.model
    def tecbase_panels(self, domain, page):
        """The tills' board (run 8a D6, run 8b T-5): today's paid orders of the search's tills, as its card Today."""
        _ = self.env._
        today = fields.Date.context_today(self)
        paid = Domain([
            ("config_id", "in", self._search(domain)), ("state", "in", ("paid", "done")),
            ("date_order", ">=", day_start(self.env, today)), ("date_order", "<", day_start(self.env, today + relativedelta(days=1))),
        ])
        hours = defaultdict(list)
        for hour, till, amount in self.env["pos.order"]._read_group(paid, ["date_order:hour", "config_id"], ["amount_total:sum"]):
            hours[hour].append((till.currency_id, amount))
        products = self.env["pos.order.line"]._read_group([("order_id", "any", paid)], ["product_id"], ["qty:sum"])
        return {
            "today": lambda: [
                panel("hour", "columns", _("Sales today by hour"), [
                    {"label": str(hour.hour % 12 or 12), "value": converted(self.env, sums), "text": money(self.env, converted(self.env, sums))} for hour, sums in hours.items()
                ]),
                panel("products", "bars", _("Top products today"), numbers(self.env, products, 4)),
            ],
        }[page]()


class StockPickingType(models.Model):
    _inherit = "stock.picking.type"

    @api.model
    def tecbase_figures(self, domain):
        _ = self.env._
        operations = self.search(domain)
        ready, late, waiting = (sum(operations.mapped(name)) for name in ("count_picking_ready", "count_picking_late", "count_picking_waiting"))
        return [
            card("ready", _("Ready to process"), str(ready), format_list(self.env, operations.warehouse_id.mapped("name"))),
            card("late", _("Late"), str(late), _("Scheduled date passed"), late > 0 and "bad"),
            card("waiting", _("Waiting"), str(waiting), _("On stock or another operation"), waiting > 0 and "warn"),
        ]

    @api.model
    def tecbase_stock_value(self, domain):
        """The card of the stock value, in a call of its own: the other cards do not wait for it (run 8a N12, N17).

        The quantity of each product x the cost that Odoo keeps on it, or on its lot, after each move: the sum of Odoo's own values of the
        stock lines, without its walk through each product's moves.
        """
        if not sees_stock_value(self.env):
            return []
        warehouses = self.search(domain).warehouse_id
        value = sum(value for _quantity, value in stock_values(self.env, [("location_id", "child_of", warehouses.view_location_id.ids)]).values())
        return [card("value", self.env._("Stock value"), money(self.env, value), format_list(self.env, warehouses.mapped("name")))]


# The rows of sale.report that are sale orders: pos_sale adds the till's orders to it (review F2, F3).
SALE_ORDERS = Domain("order_reference", "=like", "sale.order,%")


class SaleReport(models.Model):
    """The four reports of Sales (run 8b T-1, T-2): the untaxed amounts, as Odoo's own sales report sums them, of the search's orders (their
    menus' own search decides whether quotations are in)."""

    _inherit = "sale.report"

    def _tecbase_revenue(self, domain):
        return converted(self.env, self._read_group(domain, ["currency_id"], ["price_subtotal:sum"]))

    @api.model
    def tecbase_figures(self, domain):
        _ = self.env._
        today = fields.Date.context_today(self)
        month = today.replace(day=1)
        this_month = month_domain(self, domain, "date", month)
        [[orders]] = self._read_group(domain, [], ["order_reference:count_distinct"])
        # Of every order the user may read, not of the search: its filter "Sales Orders" would make it 100 %. No till order: it is no quotation (review F2).
        made = dict(self._read_group(SALE_ORDERS & Domain("date", ">=", day_start(self.env, today - relativedelta(days=90))), ["state"], ["order_reference:count_distinct"]))
        return [
            card("revenue", _("Revenue"), money(self.env, self._tecbase_revenue(this_month)), format_date(self.env, today, date_format="LLLL"), "good"),
            card("orders", _("Orders"), str(orders)),
            card("average", _("Average order"), money(self.env, self._tecbase_revenue(domain) / orders) if orders else NO_VALUE),
            card("won", _("Quotations won"), percent(made.get("sale", 0), sum(made.values())), _("Last 90 days")),
        ]

    def _tecbase_orders(self, domain):
        """The table of Salespersons: each one's quotations, those confirmed, and their share; the most orders first. No till order: it is no
        quotation (review F3)."""
        counts = defaultdict(lambda: [0, 0])
        for user, state, n in self._read_group(Domain(domain) & SALE_ORDERS, ["user_id", "state"], ["order_reference:count_distinct"]):
            counts[user][0] += n
            counts[user][1] += n if state in self._get_done_states() else 0
        found = sorted(counts.items(), key=lambda item: (-item[1][1], -item[1][0]))
        return [[user.display_name if user else self.env._("None"), str(quotes), str(orders), percent(orders, quotes)] for user, (quotes, orders) in found]

    def _tecbase_customers(self, domain):
        """New and returning: the search's customers by the date of their first confirmed order, before or in this month, and the share of those
        with more than one confirmed order in the search."""
        _ = self.env._
        month = day_start(self.env, fields.Date.context_today(self).replace(day=1))
        domain = Domain(domain) & Domain("partner_id", "!=", False)  # a till order without a customer is no customer (review F4)
        customers = [partner for [partner] in self._read_group(domain, ["partner_id"])]
        confirmed = Domain("state", "in", self._get_done_states())
        firsts = [first for _partner, first in self._read_group(confirmed & Domain("partner_id", "in", [partner.id for partner in customers]), ["partner_id"], ["date:min"])]
        orders = [n for _partner, n in self._read_group(Domain(domain) & confirmed, ["partner_id"], ["order_reference:count_distinct"])]
        return [
            {"label": _("New customers this month"), "text": str(sum(first >= month for first in firsts))},
            {"label": _("Returning customers"), "text": str(sum(first < month for first in firsts))},
            {"label": _("Repeat rate"), "text": percent(sum(n > 1 for n in orders), len(customers))},
        ]

    @api.model
    def tecbase_panels(self, domain, page):
        _ = self.env._

        table = [{"label": _("Salesperson"), "numeric": False}, *({"label": label, "numeric": True} for label in (_("Quotes"), _("Orders"), _("Won")))]
        return {
            "sales": lambda: [
                panel("month", "columns", _("Revenue by month"), by_month(self, domain, "date", "price_subtotal:sum"), wide=True),
                panel("category", "bars", _("By category"), amount_bars(self, domain, "categ_id", "price_subtotal:sum", 4)),
                panel("team", "bars", _("By sales team"), amount_bars(self, domain, "team_id", "price_subtotal:sum", 4)),
            ],
            "salespersons": lambda: [
                panel("revenue", "bars", _("Revenue by salesperson"), amount_bars(self, domain, "user_id", "price_subtotal:sum", 4)),
                {**panel("orders", "table", _("Quotations and orders"), self._tecbase_orders(domain)), "columns": table},
            ],
            "products": lambda: [
                panel("revenue", "bars", _("Top products by revenue"), amount_bars(self, domain, "product_id", "price_subtotal:sum", 5)),
                panel("quantity", "bars", _("Top products by quantity"), numbers(self.env, self._read_group(domain, ["product_id"], ["product_uom_qty:sum"]), 5)),
            ],
            "customers": lambda: [
                panel("revenue", "bars", _("Top customers by revenue"), amount_bars(self, domain, "partner_id", "price_subtotal:sum", 6)),
                panel("customers", "lines", _("New and returning"), self._tecbase_customers(domain)),
            ],
        }[page]()


class PurchaseReport(models.Model):
    """Purchase / Reporting / Purchase (run 8b T-4): the totals of Odoo's purchase report (in the company's currency), of the search."""

    _inherit = "purchase.report"

    def _tecbase_spend(self, domain):
        return converted(self.env, self._read_group(domain, ["currency_id"], ["price_total:sum"]))

    @api.model
    def tecbase_figures(self, domain):
        _ = self.env._
        today = fields.Date.context_today(self)
        month = today.replace(day=1)
        this_month = month_domain(self, domain, "date_order", month)
        [[orders, days]] = self._read_group(domain, [], ["order_id:count_distinct", "delay_pass:avg"])
        return [
            card("spend", _("Spend"), money(self.env, self._tecbase_spend(this_month)), format_date(self.env, today, date_format="LLLL")),
            card("orders", _("Orders"), str(orders)),
            card("average", _("Average order"), money(self.env, self._tecbase_spend(domain) / orders) if orders else NO_VALUE),
            card("days", _("Days to receive"), formatLang(self.env, days, digits=1) if orders else NO_VALUE),
        ]

    @api.model
    def tecbase_panels(self, domain, page):
        _ = self.env._

        return {
            "purchase": lambda: [
                panel("month", "columns", _("Spend by month"), by_month(self, domain, "date_order", "price_total:sum"), wide=True),
                panel("vendor", "bars", _("By vendor"), amount_bars(self, domain, "partner_id", "price_total:sum", 4)),
                panel("category", "bars", _("By category"), amount_bars(self, domain, "category_id", "price_total:sum", 5)),
            ],
        }[page]()


class VendorDelayReport(models.Model):
    """Purchase / Reporting / Vendor Performance (run 8b T-4): Odoo's on-time rate of each vendor, and the orders of the search's lines."""

    _inherit = "vendor.delay.report"

    @api.model
    def tecbase_panels(self, domain, page):
        _ = self.env._
        rates = dict(self._read_group(domain, ["partner_id"], ["on_time_rate:sum"]))  # Odoo's weighted rate, in %
        lines = self.env["purchase.order.line"]._read_group([("id", "in", self._search(domain))], ["partner_id"], ["order_id:count_distinct"])  # a row's id is its line's
        found = sorted(((vendor, n) for vendor, n in lines if vendor in rates), key=lambda row: -row[1])
        columns = [{"label": _("Vendor"), "numeric": False}, {"label": _("On time"), "numeric": True}, {"label": _("Orders"), "numeric": True}]
        return {
            "vendors": lambda: [{**panel("vendors", "table", _("Vendor scorecard"), [
                [vendor.display_name, percent(rates[vendor], 100), str(n)] for vendor, n in found
            ]), "columns": columns}],
        }[page]()


class StockMove(models.Model):
    """Inventory / Reporting / Moves Analysis (run 8b T-4): the search's moves; units in the product's unit (product_qty)."""

    _inherit = "stock.move"

    def _tecbase_this_month(self, domain):
        return month_domain(self, domain, "date", fields.Date.context_today(self).replace(day=1))

    @api.model
    def tecbase_figures(self, domain):
        _ = self.env._
        this_month = self._tecbase_this_month(domain)
        [[n]] = self._read_group(this_month, [], ["__count"])
        [[delivered]] = self._read_group(this_month & Domain("location_dest_id.usage", "=", "customer"), [], ["product_qty:sum"])
        [[received]] = self._read_group(this_month & Domain("location_id.usage", "=", "supplier"), [], ["product_qty:sum"])
        month = format_date(self.env, fields.Date.context_today(self), date_format="LLLL")
        return [
            card("moves", _("Moves this month"), str(n)),
            card("delivered", _("Units delivered"), number(self.env, delivered), _("%s so far", month)),
            card("received", _("Units received"), number(self.env, received)),
        ]

    @api.model
    def tecbase_panels(self, domain, page):
        _ = self.env._
        return {
            "moves": lambda: [
                panel("type", "bars", _("Moves this month by type"), numbers(self.env, self._read_group(self._tecbase_this_month(domain), ["picking_type_id"], ["__count"]), 5)),
                panel("month", "columns", _("Units moved by month"), by_month(self, domain, "date", "product_qty:sum", currency=None)),
            ],
        }[page]()


class ReportPosOrder(models.Model):
    """Point of Sale / Reporting / Orders (run 8b T-5): the till sales of the search with their taxes, in the company's currency, as Odoo's report."""

    _inherit = "report.pos.order"

    def _tecbase_sales(self, domain):
        return converted(self.env, self._read_group(domain, ["currency_id"], ["price_total:sum"]))

    @api.model
    def tecbase_figures(self, domain):
        _ = self.env._
        today = fields.Date.context_today(self)
        month = today.replace(day=1)
        this_month = month_domain(self, domain, "date", month)
        sales = self._tecbase_sales(this_month)
        [[orders]] = self._read_group(this_month, [], ["order_id:count_distinct"])
        return [
            card("month", _("This month"), money(self.env, sales), format_date(self.env, today, date_format="LLLL")),
            card("orders", _("Orders"), str(orders)),
            card("basket", _("Average basket"), money(self.env, sales / orders) if orders else NO_VALUE),
        ]

    @api.model
    def tecbase_panels(self, domain, page):
        _ = self.env._

        return {
            "orders": lambda: [
                panel("day", "columns", _("Sales by day"), by_month(self, domain, "date", "price_total:sum", period="day"), wide=True),
                panel("category", "bars", _("By category"), amount_bars(self, domain, "product_categ_id", "price_total:sum", 6)),
                panel("cashier", "bars", _("By cashier"), amount_bars(self, domain, "user_id", "price_total:sum", 2)),
            ],
        }[page]()


class AccountInvoiceReport(models.Model):
    """Invoicing / Reporting / Invoice Analysis (run 8b T-6): Odoo's untaxed amounts (a credit note takes its amount off), in each company's
    currency, of the search; the cards are of this month."""

    _inherit = "account.invoice.report"

    def _tecbase_sums(self, domain, groupby=()):
        """{group: amount} in the active company's currency."""
        sums = defaultdict(list)
        for *group, currency, amount in self._read_group(domain, [*groupby, "company_currency_id"], ["price_subtotal:sum"]):
            sums[tuple(group)].append((currency, amount))
        return {group: converted(self.env, pairs) for group, pairs in sums.items()}

    @api.model
    def tecbase_figures(self, domain):
        _ = self.env._
        today = fields.Date.context_today(self)
        month = today.replace(day=1)
        before = month - relativedelta(months=1)
        invoiced = self._tecbase_sums(month_domain(self, domain, "invoice_date", month)).get((), 0)
        last = self._tecbase_sums(month_domain(self, domain, "invoice_date", before)).get((), 0)
        refunds = Domain("move_type", "in", ("out_refund", "in_refund"))
        [[invoices]] = self._read_group(month_domain(self, domain, "invoice_date", month) & ~refunds, [], ["move_id:count_distinct"])
        [[notes]] = self._read_group(month_domain(self, domain, "invoice_date", month) & refunds, [], ["move_id:count_distinct"])
        refunded = -self._tecbase_sums(month_domain(self, domain, "invoice_date", month) & refunds).get((), 0)
        own = self._tecbase_sums(month_domain(self, domain, "invoice_date", month) & ~refunds).get((), 0)  # the invoices' own amount, without the credit notes (review F8)
        change = invoiced / last - 1 if last > 0 else None  # no change on a month below 0 (review F5)
        note = _("%(change)s on %(month)s", change=f"{change:.0%}", month=format_date(self.env, before, date_format="LLLL")) if change is not None else ""
        return [
            card("invoiced", _("Invoiced, %s", format_date(self.env, month, date_format="LLLL")), money(self.env, invoiced), note, change is not None and ("good" if change >= 0 else "bad")),
            card("invoices", _("Invoices"), str(invoices)),
            card("average", _("Average invoice"), money(self.env, own / invoices) if invoices else NO_VALUE),
            card("refunds", _("Credit notes"), money(self.env, refunded), count(notes, _("%s note"), _("%s notes"))),
        ]

    @api.model
    def tecbase_panels(self, domain, page):
        _ = self.env._

        def bars(groupby, limit):  # as many rows as the prototype's panel
            return numbers(self.env, [(group, amount) for (group,), amount in self._tecbase_sums(domain, [groupby]).items()], limit, lambda value: money(self.env, value))

        return {
            "invoices": lambda: [
                panel("month", "columns", _("Invoiced by month"), by_month(self, domain, "invoice_date", "price_subtotal:sum", currency="company_currency_id"), wide=True),
                panel("category", "bars", _("By product category"), bars("product_categ_id", 5)),
                panel("team", "bars", _("By sales team"), bars("move_id.team_id", 3)),  # "By channel" (D5)
            ],
        }[page]()


class AccountBankStatementLine(models.Model):
    """Invoicing / Reporting / Cashflow Analysis (run 8b T-6): what came in less what went out, by month, as Odoo's graph."""

    _inherit = "account.bank.statement.line"

    @api.model
    def tecbase_panels(self, domain, page):
        return {
            "cashflow": lambda: [panel("month", "columns", self.env._("Cash in and out"), by_month(self, domain, "date", "amount:sum"), wide=True)],
        }[page]()


class AccountAnalyticLine(models.Model):
    """Invoicing / Reporting / Analytic Report (run 8b T-6): revenue (the positive amounts), cost (the negative ones, shown as a positive
    amount, review F9) and margin (revenue less cost) of each analytic account, a table per plan, for this month and the month before."""

    _inherit = "account.analytic.line"

    @api.model
    def tecbase_panels(self, domain, page):
        _ = self.env._
        columns = [{"label": _("Analytic account"), "numeric": False}, *({"label": label, "numeric": True} for label in (_("Revenue"), _("Cost"), _("Margin")))]
        this_month = fields.Date.context_today(self).replace(day=1)
        # Odoo lets only the Analytic Accounting users read the plans, but shows this page to every Invoicing administrator: their names and
        # columns are read as the system (review F1); the lines keep the user's own rights.
        plans = self.env["account.analytic.plan"].sudo().search([("parent_id", "=", False)])

        def table(plan, month):
            column = plan._column_name()
            shown = Domain(domain) & Domain("date", ">=", month) & Domain("date", "<", month + relativedelta(months=1))
            sums = defaultdict(lambda: [0, 0])
            for sign, kept in ((0, Domain("amount", ">", 0)), (1, Domain("amount", "<", 0))):
                for account, currency, amount in self._read_group(shown & kept & Domain(column, "!=", False), [column, "currency_id"], ["amount:sum"]):
                    sums[account][sign] += converted(self.env, [(currency, amount)])
            if not sums:
                return None
            lines = [[account.display_name, revenue, cost] for account, (revenue, cost) in sums.items()]
            lines.append([_("Total"), sum(line[1] for line in lines), sum(line[2] for line in lines)])
            title = _("%(plan)s, %(month)s", plan=plan.name, month=format_date(self.env, month, date_format="LLLL yyyy"))
            return {**panel(f"{plan.id}-{month}", "table", title, [[name, *(money(self.env, value) for value in (revenue, -cost, revenue + cost))] for name, revenue, cost in lines]),
                    "columns": columns, "total": True}

        return {
            "analytic": lambda: [found for month in (this_month, this_month - relativedelta(months=1)) for plan in plans if (found := table(plan, month))],
        }[page]()
