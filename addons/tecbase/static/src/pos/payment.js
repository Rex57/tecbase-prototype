import { Navbar } from "@point_of_sale/app/components/navbar/navbar";
import { FeedbackScreen } from "@point_of_sale/app/screens/feedback_screen/feedback_screen";
import { PaymentScreen } from "@point_of_sale/app/screens/payment_screen/payment_screen";
import { PaymentScreenStatus } from "@point_of_sale/app/screens/payment_screen/payment_status/payment_status";
import { patch } from "@web/core/utils/patch";

patch(PaymentScreen.prototype, {
    /** The payments are the amount due: Odoo's status shows nothing then. */
    get isFullyPaid() {
        const order = this.currentOrder;
        return Boolean(this.paymentLines.length && !order.remainingDue && !order.change);
    },
});

/** A sale's change, in the currency of the payment, without the minus that Odoo gives it; empty when there is none. */
function changeText(pos, order) {
    return order.change && !order.hasRemainingDue && order.totalDue > 0
        ? pos.formatCurrency(Math.abs(order.remainingDueAmount), order.orderCurrency.id)
        : "";
}

patch(PaymentScreenStatus.prototype, {
    get amountText() {
        return changeText(this.pos, this.order) || super.amountText;
    },
});

patch(FeedbackScreen.prototype, {
    get changeToGive() {
        return changeText(this.pos, this.currentOrder);
    },
});

patch(Navbar.prototype, {
    /** The receipt is a step of the sale, so its tab is Register; Odoo shows no bar there. */
    get mainButton() {
        return this.pos.router.currentScreen() === "FeedbackScreen" ? "register" : super.mainButton;
    },
});
