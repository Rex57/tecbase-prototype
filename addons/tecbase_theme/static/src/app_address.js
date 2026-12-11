import { browser } from "@web/core/browser/browser";
import { router } from "@web/core/browser/router";
import { rpcBus } from "@web/core/network/rpc";
import { patch } from "@web/core/utils/patch";
import { WebClient } from "@web/webclient/webclient";

// The web address /app (D6; run 5 spike): Odoo's router writes and reads /odoo, the address bar shows /app.
const isApp = (path) => path === "/app" || path.startsWith("/app/");
const isOdoo = (path) => path === "/odoo" || path.startsWith("/odoo/");

// router.js: "state <-> url conversions can be patched"; every caller goes through the router object.
patch(router, {
    stateToUrl(state) {
        return super.stateToUrl(state).replace(/^\/odoo(?=\/|\?|#|$)/, "/app");
    },
    urlToState(urlObj) {
        if (isApp(urlObj.pathname)) {
            urlObj.pathname = "/odoo" + urlObj.pathname.slice(4);
        }
        const state = super.urlToState(urlObj);
        if (isOdoo(urlObj.pathname)) {
            urlObj.pathname = "/app" + urlObj.pathname.slice(5);
        }
        return state;
    },
});

// Copy of Odoo's WebClient.registerServiceWorker (web/static/src/webclient/webclient.js:173) with the scope /app.
patch(WebClient.prototype, {
    registerServiceWorker() {
        if (navigator.serviceWorker) {
            navigator.serviceWorker
                .register("/web/service-worker.js", { scope: "/app" })
                .then((registration) => {
                    if (registration.active && registration.active.state === "activated") {
                        this.serviceWorkerActivationResolvers.resolve();
                    } else {
                        const sw = registration.installing || registration.waiting || registration.active;
                        sw.addEventListener("statechange", (e) => {
                            if (e.target.state === "activated") {
                                this.serviceWorkerActivationResolvers.resolve();
                            }
                        });
                    }
                    navigator.serviceWorker.ready.then(() => {
                        if (!navigator.serviceWorker.controller) {
                            // https://stackoverflow.com/questions/51597231/register-service-worker-after-hard-refresh
                            rpcBus.trigger("CLEAR-CACHES");
                        }
                    });
                })
                .catch((error) => {
                    console.error("Service worker registration failed, error:", error);
                });
        }
    },
});

// The router read the first address before this patch: read it again.
if (isApp(browser.location.pathname)) {
    router.replaceState(router.urlToState(new URL(browser.location.href)), { replace: true, sync: true });
}

// Odoo's own click handler (router.js) takes an internal link only while the address starts with /odoo. Just before
// it runs (this listener is in the capture phase), show it /odoo addresses for the page and the link; then put /app back.
browser.addEventListener(
    "click",
    (ev) => {
        const a = ev.target.closest?.("a[href]");
        // Odoo's handler leaves "#..." links and editable content alone: so does this one.
        if (!a || a.getAttribute("href").startsWith("#") || ev.target.closest("[contenteditable]") || !isApp(browser.location.pathname) ||
            ev.button !== 0 || ev.ctrlKey || ev.metaKey || ev.shiftKey || a.target === "_blank") {
            return;
        }
        let url;
        try {
            url = new URL(a.href);
        } catch {
            return;
        }
        if (url.host !== browser.location.host || !(isApp(url.pathname) || isOdoo(url.pathname))) {
            return;
        }
        const entry = browser.history.state;
        const pageHref = browser.location.href;
        const linkHref = a.getAttribute("href");
        browser.history.replaceState(entry, "", "/odoo" + browser.location.pathname.slice(4) + browser.location.search + browser.location.hash);
        if (isApp(url.pathname)) {
            a.setAttribute("href", "/odoo" + url.pathname.slice(4) + url.search + url.hash);
        }
        browser.setTimeout(() => {
            a.setAttribute("href", linkHref);
            const path = browser.location.pathname;
            if (isOdoo(path)) {
                // the same entry: its own /app address again; a new entry (a link with a hash): its /app form
                const href = browser.history.state === entry ? pageHref : "/app" + path.slice(5) + browser.location.search + browser.location.hash;
                browser.history.replaceState(browser.history.state, "", href);
            }
        });
    },
    true
);
