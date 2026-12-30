import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import Shell from 'gi://Shell';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as LoginManager from 'resource:///org/gnome/shell/misc/loginManager.js';
import {post, snapshot} from './collector.js';

export default class DayTrace extends Extension {
    enable() {
        this._cancel = new Gio.Cancellable();
        this._panel = new PanelMenu.Button(0, 'DayTrace');
        this._panel.add_child(new St.Icon({icon_name:'preferences-system-time-symbolic',style_class:'system-status-icon'}));
        const menu = this._panel.menu;
        this._summary = new PopupMenu.PopupMenuItem('DayTrace · Connecting…', {reactive:false});
        menu.addMenuItem(this._summary);
        this._toggle = menu.addAction('Pause tracking', () => this._status(this._enabled ? 'pause' : 'resume'));
        this._toggle.setSensitive(false);
        menu.addAction('Open DayTrace', () => Shell.AppSystem.get_default().lookup_app('io.github.daytrace.DayTrace.desktop')?.activate());
        menu.connect('open-state-changed', (_,open) => { if (open) this._status('indicator'); });
        Main.panel.addToStatusArea(this.uuid, this._panel);
        this._monitor = global.backend.get_core_idle_monitor();
        this._config = {enabled: false, timeout: 300};
        this._reset = true;
        this._sleep = this._pending = this._busy = false;
        this._signals = [];
        const connect = (obj, signal, cb) => this._signals.push([obj, obj.connect(signal, cb)]);
        connect(global.display, 'notify::focus-window', () => this._send());
        if (Main.screenShield)
            connect(Main.screenShield, 'locked-changed', () => this._send());
        connect(LoginManager.getLoginManager(), 'prepare-for-sleep', (_, sleeping) => {
            this._sleep = sleeping;
            if (!sleeping) this._wake = true;
            this._send();
        });
        const cancel = this._cancel;
        Gio.DBusProxy.new_for_bus(Gio.BusType.SESSION, Gio.DBusProxyFlags.DO_NOT_AUTO_START, null,
            'org.gnome.SessionManager', '/org/gnome/SessionManager', 'org.gnome.SessionManager',
            cancel, (_, res) => {
                try {
                    const proxy = Gio.DBusProxy.new_for_bus_finish(res);
                    if (!cancel.is_cancelled()) this._session = proxy;
                } catch { return; } // idle is then reported without the inhibitor check
            });
        this._timer = GLib.timeout_add_seconds(0, 10, () => {
            this._send();
            return GLib.SOURCE_CONTINUE;
        });
        this._send();
    }

    _status(op) {
        const cancel = this._cancel;
        if (this._checking || Main.sessionMode.isLocked || Main.screenShield?.locked) return;
        this._checking = true;
        this._toggle.setSensitive(false);
        post({op},cancel,data => {
            if (cancel.is_cancelled()) return;
            this._checking = false;
            if (op !== 'indicator' && data) {
                this._send();
                this._status('indicator');
                return;
            }
            if (!data || !Number.isSafeInteger(data.active) || !Number.isSafeInteger(data.running) ||
                typeof data.enabled !== 'boolean') {
                this._summary.label.text = 'Service unavailable';
                return;
            }
            this._enabled = data.enabled;
            const mins = Math.floor(data.active / 60000);
            const state = data.enabled ? (data.desktop ? 'Tracking' : 'Desktop off') : 'Paused';
            this._summary.label.text = `${state} · Today ${Math.floor(mins/60)}h ${mins%60}m · ${data.running} agents`;
            this._toggle.label.text = data.enabled ? 'Pause tracking' : 'Resume tracking';
            this._toggle.setSensitive(true);
        });
    }

    _unwatch() {
        if (this._idle) this._monitor.remove_watch(this._idle);
        if (this._active) this._monitor.remove_watch(this._active);
        this._idle = this._active = 0;
    }

    _send() {
        if (this._busy) {
            this._pending = true;
            return;
        }
        this._panel.visible = !(Main.sessionMode.isLocked || Main.screenShield?.locked);
        const cfg = this._config;
        const win = global.display.focus_window;
        const event = snapshot(cfg, this._sleep || Main.screenShield?.locked ||
            Main.sessionMode.isLocked, this._monitor, win,
            w => Shell.WindowTracker.get_default().get_window_app(w),
            this._inhibited());
        this._untitle();
        if (cfg.titles && event.app) {
            this._window = win;
            this._title = win.connect('notify::title', () => this._send());
        }
        if (['idle', 'passive'].includes(event.state) && !this._active) {
            this._active = this._monitor.add_user_active_watch(() => {
                this._active = 0;
                this._send();
            });
        }
        this._busy = true;
        const cancel = this._cancel;
        event.reset = !!(this._reset || this._wake);
        this._wake = false;
        post(event, cancel, next => {
            if (cancel.is_cancelled()) return;
            this._reset = !next;
            this._busy = false;
            this._config = next ?? {enabled: false, timeout: 300};
            const changed = JSON.stringify(cfg) !== JSON.stringify(this._config);
            if (changed) {
                this._unwatch();
                if (next?.enabled)
                    this._idle = this._monitor.add_idle_watch(next.timeout * 1000, () => this._send());
            }
            if (this._pending || (changed && next)) {
                this._pending = false;
                this._send();
            }
        });
    }

    // SessionManager flag 8 blocks marking the session idle. Who asked is never read.
    _inhibited() {
        return !!((this._session?.get_cached_property('InhibitedActions')?.get_uint32() ?? 0) & 8);
    }

    _untitle() {
        if (this._window) this._window.disconnect(this._title);
        this._window = null;
    }

    // unlock-dialog keeps this extension running on the lock screen so locked time is recorded as
    // locked instead of missing. The panel button is hidden and no application or title is read there.
    disable() {
        this._cancel.cancel();
        this._checking = false;
        this._panel.destroy();
        this._panel = this._summary = this._toggle = null;
        GLib.Source.remove(this._timer);
        for (const [obj, id] of this._signals) obj.disconnect(id);
        this._signals = [];
        this._unwatch();
        this._untitle();
        this._monitor = this._session = null;
        post({state: 'none'}, null, () => {});
    }
}
