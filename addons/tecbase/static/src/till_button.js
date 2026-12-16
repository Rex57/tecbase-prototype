import { patch } from "@web/core/utils/patch";
import { PosOpenUIButton } from "@point_of_sale/backend/pos_open_ui_button/pos_open_ui_button";

// Run 8a D6: a till's card names what its button opens ("Open floor plan"); Odoo's other uses of the button keep its text.
patch(PosOpenUIButton.prototype, {
    get label() {
        return this.props.record.data.tecbase_card?.button || super.label;
    },
});
