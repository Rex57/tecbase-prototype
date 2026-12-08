# The TecBase image: Odoo plus the TecBase and OCA modules.
FROM odoo:20.0-20261203
LABEL org.tecbase.odoo-image="odoo:20.0-20261203"
USER root
# auto_backup's external dependencies; Odoo needs packaging to read their version bounds
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3-paramiko python3-packaging \
    && rm -rf /var/lib/apt/lists/* \
    && pip3 install --no-cache-dir --break-system-packages pysftp
COPY addons /mnt/extra-addons
COPY oca /mnt/oca
RUN sed -i 's|^addons_path = .*|addons_path = /mnt/extra-addons,/mnt/oca|' /etc/odoo/odoo.conf
USER odoo
