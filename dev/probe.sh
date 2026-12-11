#!/usr/bin/env bash
# A stuck container system makes `container exec` hang for ever: probe it first, 30 s at most.
# Usage: dev/probe.sh   (exit 0 = the Odoo container answers; 1 = it does not)
CT="${PROBE_CT:-tecbase-dev-odoo}"
container exec "$CT" true >/dev/null 2>&1 &
pid=$!
( sleep "${PROBE_SECONDS:-30}"; kill "$pid" 2>/dev/null ) >/dev/null 2>&1 &
dog=$!
if wait "$pid" 2>/dev/null; then rc=0; else rc=$?; fi
kill "$dog" 2>/dev/null; pkill -P "$dog" 2>/dev/null
# 143 = killed by the watchdog; a container that is only down fails fast with another code, and the next step says so.
if [ "$rc" = 143 ]; then echo "the container system is stuck: restart it (container system stop, then start)" >&2; exit 1; fi
exit 0
