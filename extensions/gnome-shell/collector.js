import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

// inhibited: an application, such as a call or video player, is keeping the session awake.
export function snapshot(cfg, locked, monitor, window, getApp, inhibited = false) {
    if (locked) return {state: 'locked'};
    if (!cfg.enabled) return {state: 'none'};
    const idle = monitor.get_idletime();
    const away = idle >= cfg.timeout * 1000;
    if (away && !inhibited) return {state: 'idle', idle};
    const app = window && getApp(window)?.get_id();
    if (cfg.excluded.includes(app)) return {state: 'excluded'};
    if (!app || app.length > 256) return away ? {state: 'idle', idle} : {state: 'none'};
    const title = cfg.titles ? window.get_title()?.replace(/[\p{C}\p{Z}]/gu, ' ').trim().slice(0, 512) : null;
    return {state: away ? 'passive' : 'active', app, title: title || null, ...(away && {idle})};
}

// One request per connection. All I/O runs through the Shell main loop.
export function post(event, cancel, done) {
    const client = new Gio.SocketClient({timeout: 3});
    const address = Gio.UnixSocketAddress.new(GLib.get_user_runtime_dir() + '/daytrace/service.sock');
    const body = JSON.stringify(event.op ? {v:1, op:event.op} : {v: 1, op: 'observe', tick: Math.floor(GLib.get_monotonic_time()/1000),
        app: null, title: null, ...event}) + '\n';
    let conn;
    function finish(cfg) {
        conn?.close_async(0, null, null);
        done(cfg);
    }
    client.connect_async(address, cancel, (c, res) => {
        try {
            conn = c.connect_finish(res);
            if (!conn.get_socket().get_credentials().is_same_user(new Gio.Credentials())) {
                finish(null);
                return;
            }
            conn.get_output_stream().write_all_async(new TextEncoder().encode(body), 0, cancel, (o, result) => {
                try {
                    o.write_all_finish(result);
                    const input = conn.get_input_stream();
                    const chunks = [];
                    let size = 0;
                    function read() {
                        input.read_bytes_async(16384, 0, cancel, (stream, reply) => {
                            let cfg;
                            try {
                                const bytes = stream.read_bytes_finish(reply).get_data();
                                size += bytes.length;
                                if (!bytes.length || size > 8388608) throw Error('invalid size');
                                chunks.push(bytes);
                                if (bytes.at(-1) !== 10) { read(); return; }
                                const frame = new Uint8Array(size);
                                let offset = 0;
                                for (const chunk of chunks) { frame.set(chunk, offset); offset += chunk.length; }
                                cfg = JSON.parse(new TextDecoder().decode(frame))?.data;
                                if (!event.op && (typeof cfg?.enabled !== 'boolean' ||
                                    typeof cfg.titles !== 'boolean' || !Number.isInteger(cfg.timeout) ||
                                    cfg.timeout < 10 || cfg.timeout > 3600 ||
                                    !Array.isArray(cfg.excluded) || cfg.excluded.length > 5000 ||
                                    !cfg.excluded.every(x => typeof x === 'string' && x.length <= 512)))
                                    cfg = null;
                            } catch { cfg = null; }
                            finish(cfg);
                        });
                    }
                    read();
                } catch { finish(null); }
            });
        } catch { finish(null); }
    });
}
