# The TecBase image: Odoo plus the TecBase and OCA modules.
FROM odoo:20.0-20261203 AS base
LABEL org.tecbase.odoo-image="odoo:20.0-20261203"
# The product version, the image tag; deploy/release.sh (run 10) passes it, a dev build shows "dev" (D13).
ARG TECBASE_VERSION=dev
ENV TECBASE_VERSION=$TECBASE_VERSION
USER root
# auto_backup's external dependencies; Odoo needs packaging to read their version bounds
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3-paramiko python3-packaging \
    && rm -rf /var/lib/apt/lists/* \
    && pip3 install --no-cache-dir --break-system-packages pysftp
RUN sed -i 's|^addons_path = .*|addons_path = /mnt/extra-addons,/mnt/oca|' /etc/odoo/odoo.conf
USER odoo

# Dev-only test stage (decision D8): Chromium for Odoo's browser tests; dev/start.sh builds it with --target dev-test.
# The dev containers mount addons/ and oca/, so this stage copies neither.
# Ubuntu's chromium package is a snap stub: Playwright's Chromium build (arm64 too); its node needs libatomic1.
FROM base AS dev-test
USER root
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/playwright
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3-websocket libatomic1 \
    && pip3 install --no-cache-dir --break-system-packages playwright==1.65.3 \
    && python3 -m playwright install --with-deps --no-shell chromium \
    && ln -s /opt/playwright/chromium-*/chrome-linux*/chrome /usr/local/bin/chromium \
    && rm -rf /var/lib/apt/lists/*
USER odoo

# The shipped image (the default target): no browser.
FROM base
# Not in /mnt/extra-addons: Odoo's image makes it a volume, and docker compose gives the old container's volume, with the old modules, to
# the container of an update (v1.0.1 U1). A server's odoo.conf names that folder; the variable ranks above it.
COPY addons /mnt/tecbase
COPY oca /mnt/oca
ENV ODOO_ADDONS_PATH=/mnt/tecbase,/mnt/oca
# The tecbase command of this release: `tecbase update` puts it on the server (run 10, D17)
COPY deploy/tecbase.sh /usr/local/share/tecbase/tecbase.sh
