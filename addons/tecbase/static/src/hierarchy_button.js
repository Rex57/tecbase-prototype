import { nameNewButton } from "@tecbase/new_button";
import { HierarchyController } from "@web_hierarchy/hierarchy_controller";

// Odoo loads this view when a screen asks for it, so this file is in the same lazy bundle (run 8 F37).
nameNewButton(HierarchyController);
