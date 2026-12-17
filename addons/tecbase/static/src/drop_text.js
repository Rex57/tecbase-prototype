import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { FileUploadKanbanRenderer } from "@account/views/file_upload_kanban/file_upload_kanban_renderer";
import { FileUploadListRenderer } from "@account/views/file_upload_list/file_upload_list_renderer";
import { ExpenseKanbanRenderer } from "@hr_expense/views/kanban";
import { ExpenseListRenderer } from "@hr_expense/views/list";

// A file over the lists and boards of invoices and bills: Odoo's text promises an AI that Community does not have (run 8 F7).
// The journal cards: models/account_journal.py.
for (const { prototype } of [FileUploadKanbanRenderer, FileUploadListRenderer]) {
    patch(prototype, {
        setup() {
            super.setup();
            this.dropZoneTitle = _t("Drop a file to make a draft");
        },
    });
}

// A file over the managers' lists of expenses, which make none (run 8 F19): nothing happens, and the browser does not open the file.
for (const { prototype } of [ExpenseKanbanRenderer, ExpenseListRenderer]) {
    patch(prototype, {
        highlight(ev) {
            if (this.props.list.context.create === false) {
                ev.preventDefault();
                return;
            }
            super.highlight(ev);
        },
        async onDrop(ev) {
            if (this.props.list.context.create === false) {
                ev.preventDefault();
                return;
            }
            await super.onDrop(ev);
        },
    });
}
