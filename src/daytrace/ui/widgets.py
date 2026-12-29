import gi

from ..timeline import lanes as partition

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from datetime import datetime  # noqa: E402

from gi.repository import Adw, Gdk, GLib, Gtk, Pango  # noqa: E402, F401

COLORS = ["#3584e4", "#2aa88a", "#9767d9", "#e89530", "#dd6285", "#778799", "#a1a7b0"]


def duration(ms):
    if ms is None:
        return "Unknown"
    if 0 < abs(ms) < 1000:
        return f"{ms} ms"
    seconds = abs(ms) // 1000
    h, m = divmod(seconds // 60, 60)
    return ("−" if ms < 0 else "") + (f"{h}h {m:02}m" if h else f"{m}m" if m else f"{seconds}s")


def state_name(state):
    return {"passive": "Kept awake", "unknown": "No data"}.get(state, state.capitalize())


def clock(t):
    return datetime.fromtimestamp(t / 1000).strftime("%H:%M")


def box(horizontal=False, spacing=10, pad=0, css=None):
    b = Gtk.Box(
        orientation=Gtk.Orientation.HORIZONTAL if horizontal else Gtk.Orientation.VERTICAL,
        spacing=spacing,
    )
    if pad:
        for side in ("top", "bottom", "start", "end"):
            getattr(b, "set_margin_" + side)(pad)
    if css:
        b.add_css_class(css)
    return b


def text(value, style="", expand=False):
    t = Gtk.Label(label=str(value), xalign=0, hexpand=expand, ellipsize=Pango.EllipsizeMode.END)
    for name in style.split():
        t.add_css_class(name)
    if len(str(value)) > 26:
        t.set_tooltip_text(str(value))
    return t


def button(label, action, icon=None, style="flat"):
    b = Gtk.Button(icon_name=icon) if icon else Gtk.Button(label=label)
    b.set_tooltip_text(label)
    b.update_property([Gtk.AccessibleProperty.LABEL], [label])
    b.set_valign(Gtk.Align.CENTER)
    for name in style.split():
        b.add_css_class(name)
    b.connect("clicked", lambda *_: action())
    return b


def card(title, action=None):
    frame = box(css="card")
    inner = box(pad=18, spacing=14)
    frame.append(inner)
    row = box(True)
    row.append(text(title, "heading", True))
    if action:
        row.append(action)
    inner.append(row)
    return frame, inner


def line(title, value, sub=None, action=None):
    row = box(True, 12)
    labels = box(spacing=3)
    labels.append(text(title, "", True))
    if sub:
        labels.append(text(sub, "dim-label caption", True))
    row.append(labels)
    row.append(text(value, "numeric"))
    if action:
        row.append(button("Details", action, "go-next-symbolic"))
    return row


def dropdown(values, selected=None):
    d = Gtk.DropDown.new_from_strings(values)
    if selected in values:
        d.set_selected(values.index(selected))
    return d


def choice(widget):
    return widget.get_selected_item().get_string()


def timeline(data, open_event):
    rows = data["human"] + data["sessions"]
    if not rows:
        return text("No observations on this date", "dim-label")
    start = min(r["start"] for r in rows)
    end = max(max(r["end"] for r in rows), start + 60000)
    start, end = data.get("view", (start, end))
    lanes = [data["human"], *partition(data["sessions"])]
    palette: dict = {}
    for key, value in dict(
        unknown="#888888",
        locked="#675b83",
        paused="#d1903b",
        excluded="#aa5764",
        idle="#8498ad",
        passive="#4f9d98",
        suspended="#4b5563",
        agents="#9b6cd6",
    ).items():
        color = Gdk.RGBA()
        color.parse(value)
        palette[key] = color
    for n, category in enumerate(data["categories"]):
        color = Gdk.RGBA()
        color.parse(COLORS[(n - 1) % 7])
        palette["active", category] = color
    if len(lanes) == 1:
        lanes.append([])
    view = box(spacing=6)
    for i, lane in enumerate(lanes[:8]):
        row = box(True)
        name = text("Human" if not i else f"Agent {i}", "caption")
        name.set_size_request(64, -1)
        row.append(name)
        area = Gtk.DrawingArea(hexpand=True, content_height=24)

        def draw(widget, cr, w, h, lane=lane, i=i):
            draw_lane(cr, w, h, lane, palette, start, end)

        area.set_draw_func(draw)
        gesture = Gtk.GestureClick()

        def clicked(g, n, x, y, lane=lane):
            t = start + x * (end - start) / g.get_widget().get_width()
            for r in lane:
                if r["start"] <= t < r["end"]:
                    open_event(r)
                    break

        gesture.connect("released", clicked)
        area.add_controller(gesture)
        area.set_cursor_from_name("pointer")
        area.set_tooltip_text("Select a segment to inspect it")
        row.append(area)
        view.append(row)
    if len(lanes) > 8:
        view.append(text("More concurrent sessions in the event list", "caption"))
    times = box(True)
    times.set_margin_start(74)
    for j in range(5):
        times.append(
            text(
                datetime.fromtimestamp((start + j * (end - start) // 4) / 1000).strftime(
                    "%b %d %H:%M" if end - start > 86400000 else "%H:%M"
                ),
                "caption dim-label",
                j != 4,
            )
        )
    view.append(times)
    return view


def draw_lane(cr, w, h, lane, palette, start, end):
    cr.set_source_rgba(0.5, 0.5, 0.5, 0.11)
    cr.paint()
    previous = None
    scale = w / (end - start)
    for r in lane:
        # A subpixel cluster has only one drawable column. The complete list
        # and hit testing keep every event available at higher zoom levels.
        left = (r["start"] - start) * scale
        width = (r["end"] - r["start"]) * scale
        column = int(left)
        if width < 1 and previous == column:
            continue
        previous = column
        state = r.get("state", "agents")
        color = palette[("active", r["category"]) if state == "active" else state]
        cr.set_source_rgba(color.red, color.green, color.blue, 0.16 if state == "unknown" else 0.92)
        cr.rectangle(
            left,
            0,
            max(1, width - 1),
            h,
        )
        cr.fill()
