import { businessLinks } from "@tecbase_theme/account_page/account_page";
import { _t } from "@web/core/l10n/translation";

// The Business links at the side of the account pages (run 8 D11): the sales teams, before the Apps as in the prototype.
businessLinks.splice(-1, 0, { icon: "group", name: _t("Teams"), action: "sales_team.crm_team_action_config" });
