def _post_init_hook(env):
    # Email buttons in TecBase blue where Odoo's purple (or nothing, which shows purple) is still set; an owner's colour stays (D6).
    env["res.company"].search(
        ["|", ("email_secondary_color", "=ilike", "#875a7b"), ("email_secondary_color", "=", False)]
    ).email_secondary_color = "#205ad2"
