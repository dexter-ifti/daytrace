import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

export function snapshot(cfg, locked, monitor, window, getApp) {
    if (locked) return {state: 'locked'};
    if (!cfg.enabled) return {state: 'none'};
    if (monitor.get_idletime() >= cfg.timeout * 1000) return {state: 'idle'};
    const app = window && getApp(window)?.get_id();
    if (cfg.excluded.includes(app)) return {state: 'excluded'};
    if (!app || app.length > 256) return {state: 'none'};
    const title = cfg.titles ? window.get_title()?.replace(/[\p{C}\p{Z}]/gu, ' ').trim().slice(0, 512) : null;
    return {state: 'active', app, title: title || null};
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
            conn.get_output_stream().write_all_async(new TextEncoder().encode(body), 0, cancel, (o, result) => {
                try {
                    o.write_all_finish(result);
                    const input = new Gio.DataInputStream({base_stream: conn.get_input_stream()});
                    input.read_line_async(0, cancel, (stream, reply) => {
                        let cfg;
                        try {
                            const [line] = stream.read_line_finish_utf8(reply);
                            cfg = JSON.parse(line)?.data;
                        } catch { cfg = null; }
                        finish(cfg);
                    });
                } catch { finish(null); }
            });
        } catch { finish(null); }
    });
}
