import { Component, onMounted, onWillStart, onWillUnmount, signal, useProps } from "@odoo/owl";
import { browser } from "@web/core/browser/browser";
import { _t } from "@web/core/l10n/translation";
import { ConnectionLostError } from "@web/core/network/rpc";
import { registry } from "@web/core/registry";
import { Mutex } from "@web/core/utils/concurrency";
import { useService } from "@web/core/utils/hooks";
import { standardActionServiceProps } from "@web/webclient/actions/action_plugin";

const COLUMNS = [
    { state: "prepare", name: _t("To prepare"), empty: _t("Nothing to prepare."), button: _t("All done"), next: "ready" },
    { state: "ready", name: _t("Ready to serve"), empty: _t("Nothing waiting at the pass."), button: _t("Served"), next: "served" },
    { state: "served", name: _t("Served"), empty: _t("Nothing served yet.") },
];
const SERVED_SHOWN = 6; // the server gives as many of each station (models/kitchen_ticket.py)
const READ_EVERY = 30000; // ms: the board is right also when a live message is lost
const ANSWER_LIMIT = 20000; // ms: a call that gets no answer does not hold the next reads
const SOUND_KEY = "tecbase.kitchen_sound";
const SOUND = "/point_of_sale/static/src/sounds/order-receive-tone";

/** The Kitchen Display (the prototype's kitchen.html): the kitchen tickets in three columns, of all stations or of one. */
export class KitchenBoard extends Component {
    static template = "tecbase_kitchen.Board";
    props = useProps({ ...standardActionServiceProps });
    columns = COLUMNS;
    board = signal({ stations: [], tickets: [] });
    station = signal(false); // the id of the chosen one; false: all stations
    now = signal(Date.now());
    offline = signal(false); // the last read failed
    sound = signal(browser.localStorage.getItem(SOUND_KEY) !== "off");
    refused = signal(false); // the browser plays no sound before a tap on the page

    setup() {
        this.orm = useService("orm");
        this.mutex = new Mutex(); // the answers come in the order of the taps, so an old board never replaces a new one
        const bus = useService("bus_service");
        onWillStart(() => this.load("get_board", []));
        let timer, unsubscribe;
        onMounted(() => {
            unsubscribe = bus.subscribe("tecbase_kitchen/changed", () => this.read());
            bus.start();
            timer = browser.setInterval(() => {
                this.now.set(Date.now());
                this.read();
            }, READ_EVERY);
            if (this.sound()) {
                this.play(0.01); // too low to hear: it shows now, and not at the first ticket, that the browser refuses the sound
            }
        });
        onWillUnmount(() => {
            unsubscribe();
            browser.clearInterval(timer);
        });
    }

    /** Read all tickets again, with no sign of it on the screen; a read that waits for its turn is enough for more messages. */
    async read() {
        if (!this.waits) {
            this.waits = true;
            await this.load("get_board", [], true);
        }
    }

    load(method, args, background = false) {
        return this.mutex.exec(async () => {
            if (background) {
                this.waits = false;
            }
            try {
                const board = await this.ask(background ? this.orm.silent : this.orm, method, args);
                this.now.set(Date.now());
                this.board.set({ ...board, at: this.now() });
                this.offline.set(false);
                this.ring(board.tickets);
            } catch (error) {
                if (!background && !(error instanceof ConnectionLostError)) {
                    throw error;
                }
                this.offline.set(true);
            }
        });
    }

    /** The server's answer; no answer in time is a lost connection. */
    async ask(orm, method, args) {
        let timer;
        const limit = new Promise((resolve, reject) => {
            timer = browser.setTimeout(() => reject(new ConnectionLostError()), ANSWER_LIMIT);
        });
        try {
            return await Promise.race([orm.call("tecbase.kitchen.ticket", method, args), limit]);
        } finally {
            browser.clearTimeout(timer);
        }
    }

    /** The sound of a ticket that is new to this board, of the chosen station; a course that waits is new when the waiter fires it. */
    ring(tickets) {
        const started = tickets.filter((ticket) => !ticket.waits);
        const isNew = (ticket) => ticket.state === "prepare" && !this.known.has(ticket.id) && this.isShown(ticket);
        if (this.known && this.sound() && started.some(isNew)) {
            this.play();
        }
        this.known = new Set(started.map((ticket) => ticket.id));
    }

    async play(volume = 1) {
        if (!this.audio) {
            this.audio = new browser.Audio();
            this.audio.src = SOUND + (this.audio.canPlayType("audio/ogg; codecs=vorbis") ? ".ogg" : ".mp3");
        }
        this.audio.volume = volume;
        this.audio.currentTime = 0;
        try {
            await this.audio.play();
            this.refused.set(false);
        } catch (error) {
            this.refused.set(error.name === "NotAllowedError");
        }
    }

    switchSound() {
        this.sound.set(!this.sound());
        browser.localStorage.setItem(SOUND_KEY, this.sound() ? "on" : "off");
        if (this.sound()) {
            this.play();
        } else {
            this.audio?.pause();
        }
    }

    setDish(ticket, dish) {
        return this.load("set_dish", [ticket.id, dish.id, !dish.done]);
    }

    setState(ticket, state) {
        return this.load("set_state", [ticket.id, state]);
    }

    tickets(state) {
        const tickets = this.board().tickets.filter((ticket) => ticket.state === state && this.isShown(ticket));
        return state === "served" ? tickets.slice(0, SERVED_SHOWN) : tickets;
    }

    isShown(ticket) {
        return !this.station() || ticket.station.id === this.station();
    }

    /** The late time of the stations on the board, when it is the same for all. */
    lateMinutes() {
        const minutes = new Set(this.board().stations.filter(({ id }) => !this.station() || id === this.station()).map((station) => station.late_minutes));
        return minutes.size === 1 ? [...minutes][0] : 0;
    }

    /** The minutes of a ticket in its column. The server gives them at a read, and they go on with no connection too. */
    minutes({ age }) {
        return Math.floor((age + (this.now() - this.board().at) / 1000) / 60);
    }

    isLate(ticket) {
        return ticket.state === "prepare" && !ticket.waits && this.minutes(ticket) >= ticket.station.late_minutes;
    }

    time(ticket) {
        const minutes = this.minutes(ticket);
        if (minutes < 1) {
            return _t("just now");
        }
        return minutes < 60 ? _t("%s min", minutes) : _t("%(hours)s h %(minutes)s min", { hours: Math.floor(minutes / 60), minutes: minutes % 60 });
    }
}

registry.category("actions").add("tecbase_kitchen.board", KitchenBoard);
