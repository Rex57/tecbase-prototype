import { Component, useProps } from "@odoo/owl";
import { _t } from "@web/core/l10n/translation";
import { registry } from "@web/core/registry";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

const COLUMNS = [
    { state: "prepare", name: _t("To prepare"), empty: _t("Nothing to prepare.") },
    { state: "ready", name: _t("Ready to serve"), empty: _t("Nothing waiting at the pass.") },
    { state: "served", name: _t("Served"), empty: _t("Nothing served yet.") },
];

/** The Kitchen Display (the prototype's kitchen.html): the kitchen tickets in three columns. */
export class KitchenBoard extends Component {
    static template = "tecbase_kitchen.Board";
    props = useProps({ ...standardActionServiceProps });
    columns = COLUMNS;
}

registry.category("actions").add("tecbase_kitchen.board", KitchenBoard);
