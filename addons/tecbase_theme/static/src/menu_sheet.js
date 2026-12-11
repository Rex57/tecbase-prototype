import { Component, onWillStart, t, useProps } from "@odoo/owl";
import { useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { NavBar } from "@web/webclient/navbar/navbar";

/**
 * The phone menu sheet (ui-reference product-navigation.js, .gn-all): the current app's menus,
 * then all apps by group from ir.ui.menu.get_tecbase_home(). It takes the place of Odoo's side menu (D5).
 */
export class MenuSheet extends Component {
    static template = "tecbase_theme.MenuSheet";
    props = useProps({
        app: t.any(),
        close: t.any(),
    });

    setup() {
        this.menu = useService("menu");
        this.orm = useService("orm");
        onWillStart(async () => {
            this.groups = await this.orm.call("ir.ui.menu", "get_tecbase_home", []);
        });
    }

    get sections() {
        return this.props.app ? this.menu.getMenuAsTree(this.props.app.id).childrenTree : [];
    }

    async open(menu) {
        await this.menu.selectMenu(menu);
        this.props.close();
    }
}

patch(NavBar, { components: { ...NavBar.components, MenuSheet } });
