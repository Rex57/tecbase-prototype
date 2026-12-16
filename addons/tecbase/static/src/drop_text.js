import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { FileUploadKanbanRenderer } from "@account/views/file_upload_kanban/file_upload_kanban_renderer";
import { FileUploadListRenderer } from "@account/views/file_upload_list/file_upload_list_renderer";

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
