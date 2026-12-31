import weakref
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta

from .. import __version__
from ..analytics import STATES, trends
from ..core import Error, log
from ..ipc import request
from ..privacy import startup, write_file
from ..timeline import viewport
from .widgets import (
    COLORS,
    Adw,
    Gdk,
    GLib,
    Gtk,
    box,
    button,
    card,
    choice,
    clock,
    dropdown,
    duration,
    line,
    state_name,
    text,
    timeline,
)

PAGES = ["Overview", "Timeline", "Applications", "AI Agents", "Projects", "Insights", "Settings"]
ICONS = [
    "view-grid-symbolic",
    "view-list-symbolic",
    "application-x-executable-symbolic",
    "utilities-terminal-symbolic",
    "folder-symbolic",
    "starred-symbolic",
    "preferences-system-symbolic",
]


class Client:
    def __init__(self, demo):
        self.demo = demo
        self.preview = None
        self.startup_status = None

    def close(self):
        if self.preview:
            self.preview.api.s.db.close()
            self.preview.temp.cleanup()
            self.preview = None

    def call(self, op, **kw):
        if self.demo:
            from .demo import Demo

            if self.preview is None:
                self.preview = Demo()
            return self.preview.call(op, **kw)
        return request(op, **kw)

    def work(self, op, kw, first, day):
        if op == "export":
            write_file(
                kw["path"], self.call("history", first=kw["first"], last=kw["last"]), kw["fmt"]
            )
        elif op == "startup" and not self.demo:
            startup(kw["enabled"])
            self.startup_status = None
        elif op == "resume" and kw.pop("login", False) and not self.demo:
            # Change startup first. If it fails nothing is recorded and the dialog can be retried.
            startup(True)
            self.startup_status = None
            self.call(op)
        elif op:
            self.call(op, **kw)
        if not self.demo and self.startup_status is None:
            self.startup_status = startup()
        data = self.call("report", first=first, last=day)
        if not self.demo and day == str(date.today()) and any(g["notify"] for g in data["goals"]):
            data["alerts"] = self.call("alerts")
        return data, self.startup_status


def deliver(ref, serial, op, future):
    window = ref()
    if window and not window.closed and serial == window.serial:
        window.finish(op, future)


class Window(Adw.ApplicationWindow):
    def __init__(self, app, demo):
        super().__init__(application=app, title="DayTrace", default_width=1120, default_height=830)
        self.demo = demo
        self.pool = ThreadPoolExecutor(1)
        self.client = Client(demo)
        self.closed = False
        self.welcomed = False
        self.serial = 0
        self.pending_read = None
        self.startup_status = None
        self.first = self.day = date.today()
        self.page = 0
        self.data = {}
        self.filters = {}
        self.zoom, self.index = 1, 0
        self.count = 40
        self.split = Adw.OverlaySplitView(min_sidebar_width=194, max_sidebar_width=216)
        side = box(spacing=0)
        side.add_css_class("sidebar")
        head = Adw.HeaderBar(show_end_title_buttons=False)
        head.set_title_widget(text("DayTrace", "title-3"))
        side.append(head)
        self.nav = Gtk.ListBox(css_classes=["navigation-sidebar"], vexpand=True)
        for i, title in enumerate(PAGES):
            row = box(True, 14, 9)
            row.append(Gtk.Image.new_from_icon_name(ICONS[i]))
            row.append(text(title))
            self.nav.append(row)
        self.nav.select_row(self.nav.get_row_at_index(0))
        self.nav.connect("row-selected", lambda _, r: self.show_page(r.get_index()) if r else None)
        side.append(self.nav)
        self.health = text("Demo data" if demo else "Connecting…", "dim-label caption")
        foot = box(pad=18)
        foot.append(self.health)
        side.append(foot)
        self.split.set_sidebar(side)
        body = box(spacing=0)
        header = Adw.HeaderBar()
        header.pack_start(button("Toggle sidebar", self.toggle, "sidebar-show-symbolic"))
        controls = box(True, 0, css="linked")
        controls.append(
            button("Previous date", lambda: self.shift(-1), "go-previous-symbolic", style="")
        )
        self.datebutton = button("Choose date", self.calendar, style="")
        controls.append(self.datebutton)
        controls.append(button("Next date", lambda: self.shift(1), "go-next-symbolic", style=""))
        header.set_title_widget(controls)
        header.pack_end(button("Refresh", self.load, "view-refresh-symbolic"))
        self.pause = button("Tracking", self.toggle_tracking, style="pill")
        header.pack_end(self.pause)
        body.append(header)
        if demo:
            body.append(Adw.Banner(title="Demo mode · Synthetic data only", revealed=True))
        self.scroll = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        body.append(self.scroll)
        self.split.set_content(body)
        self.overlay = Adw.ToastOverlay(child=self.split)
        self.set_content(self.overlay)
        self.set_size_request(480, 420)
        bp = Adw.Breakpoint.new(Adw.BreakpointCondition.parse("max-width: 800px"))
        bp.add_setter(self.split, "collapsed", True)
        self.add_breakpoint(bp)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self.key)
        self.add_controller(keys)
        self.connect("close-request", self.close_pool)
        self.load()

    def close_pool(self, *_):
        if self.closed:
            return False
        self.closed = True
        self.serial += 1
        if self.pending_read:
            self.pending_read.cancel()
        self.pool.submit(self.client.close)
        self.pool.shutdown(wait=False)
        return False

    def key(self, _, key, code, state):
        if state & Gdk.ModifierType.CONTROL_MASK:
            if Gdk.KEY_1 <= key <= Gdk.KEY_7:
                self.navigate(key - Gdk.KEY_1)
            elif key == Gdk.KEY_r:
                self.load()
            elif key == Gdk.KEY_Left:
                self.shift(-1)
            elif key == Gdk.KEY_Right:
                self.shift(1)
            else:
                return False
            return True
        return False

    def toggle(self):
        self.split.set_show_sidebar(not self.split.get_show_sidebar())

    def navigate(self, i):
        self.nav.select_row(self.nav.get_row_at_index(i))

    def show_page(self, i):
        self.page = i
        if self.split.get_collapsed():
            self.split.set_show_sidebar(False)
        self.count = 40
        if self.data:
            self.render()

    def shift(self, n):
        offset = timedelta(days=n * ((self.day - self.first).days + 1))
        self.select_range(self.first + offset, self.day + offset)

    def select_range(self, first, last):
        if first.year < 1971 or last.year > 9998 or not 0 <= (last - first).days < 366:
            self.overlay.add_toast(Adw.Toast(title="Choose 1–366 dates in chronological order"))
            return
        self.first, self.day = first, last
        self.filters.clear()
        self.index = 0
        self.count = 40
        self.load()

    def calendar(self):
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        month = today.replace(day=1)
        yesterday = today - timedelta(days=1)
        prior = month - timedelta(days=1)
        options = [
            ("Today", today, today),
            ("Yesterday", yesterday, yesterday),
            ("This week", monday, today),
            ("Last week", monday - timedelta(days=7), monday - timedelta(days=1)),
            ("This month", month, today),
            ("Last month", prior.replace(day=1), prior),
        ]
        pop = Gtk.Popover()
        pop.set_parent(self.datebutton)
        content = box(spacing=4, pad=6)

        def apply(a, b):
            pop.popdown()
            self.select_range(a, b)

        for title, a, b in options:
            content.append(button(title, lambda a=a, b=b: apply(a, b)))
        start = Gtk.Entry(text=str(self.first))
        end = Gtk.Entry(text=str(self.day))
        content.append(text("Custom range · YYYY-MM-DD", "caption"))
        for field, name in [(start, "First date"), (end, "Last date")]:
            field.update_property([Gtk.AccessibleProperty.LABEL], [name])
            content.append(field)

        def custom():
            try:
                apply(date.fromisoformat(start.get_text()), date.fromisoformat(end.get_text()))
            except ValueError:
                self.overlay.add_toast(Adw.Toast(title="Enter two ISO dates"))

        content.append(button("Apply dates", custom, style="suggested-action"))
        pop.set_child(content)
        pop.connect("closed", lambda p: p.unparent())
        pop.popup()

    def toggle_tracking(self):
        if self.data["settings"]["enabled"]:
            self.load("pause")
        else:
            fields = [
                (
                    "Record foreground application IDs, idle time and the lifetimes of agents you wrap or connect with hooks. Titles follow your settings.",
                    None,
                )
            ]
            login = Gtk.CheckButton(label="Start DayTrace when I log in", active=True)
            offer = self.startup_status == "disabled"
            if offer:
                fields.append(
                    (
                        "Unless DayTrace starts at login, recording stops at your next logout or restart.",
                        login,
                    )
                )
            self.form(
                "Enable tracking?",
                fields,
                lambda: self.load("resume", login=offer and login.get_active()),
                "Enable",
            )

    def load(self, op=None, **kw):
        if self.closed:
            return
        self.serial += 1
        serial = self.serial
        day = str(self.day)
        self.datebutton.set_label(
            (
                self.first.strftime("%b %-d") + " – "
                if self.first != self.day
                else "Today · "
                if self.day == date.today()
                else ""
            )
            + self.day.strftime("%b %-d, %Y")
        )
        self.pause.set_sensitive(False)
        if not op:
            self.data = {}
        if not self.data:
            self.scroll.set_child(
                Gtk.Spinner(spinning=True, halign=Gtk.Align.CENTER, valign=Gtk.Align.CENTER)
            )

        if self.pending_read:
            self.pending_read.cancel()
        task = self.pool.submit(self.client.work, op, kw, str(self.first), day)
        self.pending_read = None if op else task
        ref = weakref.ref(self)
        task.add_done_callback(
            lambda f: GLib.idle_add(deliver, ref, serial, op, f, priority=GLib.PRIORITY_DEFAULT)
        )

    def finish(self, op, f):
        try:
            self.data, self.startup_status = f.result()
            if self.data.get("alerts"):
                from gi.repository import Gio

                self.get_application().send_notification(
                    "daytrace-goals", Gio.Notification.new("DayTrace · Personal threshold reached")
                )
            if op == "export":
                self.overlay.add_toast(Adw.Toast(title="Export saved"))
        except Exception as e:
            log("load_failed", e)
            msg = (
                str(e)
                if isinstance(e, Error)
                else "Could not complete request. Check your entries."
            )
            if self.data and op:
                self.overlay.add_toast(Adw.Toast(title=msg))
                self.pause.set_sensitive(True)
                return
            self.data = {}
            page = Adw.StatusPage(
                title="DayTrace unavailable",
                description=msg,
                icon_name="dialog-warning-symbolic",
            )
            page.set_child(button("Try again", self.load, style="suggested-action"))
            self.scroll.set_child(page)
            return
        self.render()
        if (
            not self.demo
            and not self.welcomed
            and not self.data["settings"]["onboarded"]
            and not self.data["settings"]["enabled"]
        ):
            self.welcomed = True
            self.welcome()

    def welcome(self):
        self.form(
            "Welcome to DayTrace",
            [
                (
                    "Tracking starts paused. Press Enable when ready, choose whether DayTrace starts at login, and use Pause in the header or top panel at any time.",
                    None,
                ),
                (
                    "Foreground app IDs, idle periods and agent process lifetimes stay in your local XDG data folder under daytrace/history.sqlite. Titles default off. No keystrokes, prompts or command output.",
                    None,
                ),
                (
                    "Desktop installs include the extension. Log in again and enable DayTrace in GNOME Extensions. Check exclusions and retention in Settings. Switch apps and run daytrace doctor. Look for a connected collector and check Timeline.",
                    None,
                ),
                (
                    "For coding sessions run daytrace integrations setup claude or codex once, or start any command with daytrace run --agent NAME -- COMMAND.",
                    None,
                ),
                (
                    "Remote imports require an explicit transfer. Browser attribution is experimental and unavailable in this build.",
                    None,
                ),
            ],
            lambda: self.load("configure", key="onboarded", value=True),
            "Got it",
        )

    def form(self, title, fields, save=None, accept="Save"):
        dialog = Adw.MessageDialog(transient_for=self, heading=title, modal=True)
        content = box()
        for name, widget in fields:
            t = Gtk.Label(label=name, wrap=True, xalign=0)
            content.append(t)
            if widget is not None:
                if not (isinstance(widget, Gtk.CheckButton) and widget.get_label()):
                    widget.update_property([Gtk.AccessibleProperty.LABEL], [name])
                content.append(widget)
        dialog.set_extra_child(content)
        dialog.add_response("cancel", "Cancel" if save else "Close")
        if save:
            dialog.add_response("yes", accept)
            dialog.set_response_appearance(
                "yes",
                Adw.ResponseAppearance.DESTRUCTIVE
                if accept == "Delete"
                else Adw.ResponseAppearance.SUGGESTED,
            )
            dialog.connect("response", lambda _, r: save() if r == "yes" else None)
        dialog.present()

    def section(self, title, action=None, parent=None):
        frame, inside = card(title, action)
        (parent or self.body).append(frame)
        return inside

    def render(self):
        d = self.data
        enabled = d["settings"]["enabled"]
        self.health.set_label("Demo · Synthetic" if self.demo else "Desktop " + d["collector"])
        self.pause.set_label("Pause" if enabled else "Enable")
        self.pause.set_sensitive(True)
        if enabled:
            self.pause.remove_css_class("suggested-action")
        else:
            self.pause.add_css_class("suggested-action")
        self.body = box(spacing=18, pad=24)
        self.body.append(text(PAGES[self.page], "title-1"))
        if self.page == 0:
            if not self.demo and (not enabled or d["collector"] != "connected"):
                self.body.append(
                    text(
                        "Tracking paused"
                        if not enabled
                        else "Desktop offline · Check the GNOME extension",
                        "warning",
                    )
                )
            if not self.demo and enabled and self.startup_status == "disabled":
                notice = box(True, 12)
                notice.append(
                    text("Recording stops at your next logout or restart", "warning", True)
                )
                notice.append(button("Start at login", lambda: self.load("startup", enabled=True)))
                self.body.append(notice)
            grid = Gtk.FlowBox(
                selection_mode=Gtk.SelectionMode.NONE,
                homogeneous=True,
                min_children_per_line=2,
                max_children_per_line=4,
                column_spacing=6,
                row_spacing=6,
            )
            for i, (key, name) in enumerate(
                [
                    ("active", "Active time"),
                    ("idle", "Idle time"),
                    ("agents", "Agent coverage"),
                    ("overlap", "Overlap"),
                ]
            ):
                frame = box(css="card")
                inner = box(pad=16)
                frame.append(inner)
                inner.append(text(name, "dim-label"))
                inner.append(
                    text(
                        duration(d["summary"][key]),
                        "title-1 " + ["accent", "", "success", "accent"][i],
                    )
                )
                prev = d["previous"]
                inner.append(
                    text(
                        "Prior " + duration(prev[key])
                        if prev["active"] or prev["idle"] or prev["agents"]
                        else "No prior sample",
                        "caption dim-label",
                    )
                )
                grid.insert(frame, -1)
            self.body.append(grid)
            if d["goals"]:
                group = self.section("Personal thresholds · through " + str(self.day))
                for g in d["goals"]:
                    group.append(
                        line(
                            g["target"] or "Uninterrupted activity",
                            duration(g["value"]) + " / " + duration(g["minutes"] * 60000),
                            "Week to date"
                            if g["kind"] == "project"
                            else "Daily limit"
                            if g["kind"] == "limit"
                            else "Daily",
                        )
                    )
                    group.append(
                        Gtk.ProgressBar(fraction=min(1, g["value"] / (60000 * g["minutes"])))
                    )
            self.body.append(
                Gtk.Label(
                    label="Active measures foreground use up to your last input. Coverage combines simultaneous processes once. Overlap is the time both streams were observed.",
                    wrap=True,
                    xalign=0,
                    css_classes=["dim-label", "caption"],
                )
            )
            self.body.append(
                Gtk.Label(
                    label="  ·  ".join(
                        [
                            "Away (idle + locked) "
                            + duration(d["summary"]["idle"] + d["summary"]["locked"])
                        ]
                        + [
                            state_name(k) + " " + duration(d["summary"][k])
                            for k in STATES
                            if k != "idle" and d["summary"][k]
                        ]
                    ),
                    wrap=True,
                    xalign=0,
                    css_classes=["caption"],
                )
            )
            if d["summary"]["passive"] or d["summary"]["unknown"]:
                self.body.append(
                    Gtk.Label(
                        label="Kept awake: no input while an app, such as a call or video, held the screen on. No data: the computer was off, no window had focus or the collector was not connected.",
                        wrap=True,
                        xalign=0,
                        css_classes=["dim-label", "caption"],
                    )
                )
        if d["dense"] and self.page in (0, 1, 4):
            self.body.append(
                Gtk.Label(
                    label="Showing totals only for desktop activity. Choose a shorter range for individual intervals.",
                    wrap=True,
                    xalign=0,
                )
            )
        if self.page in (0, 1):
            c = self.section(
                "Activity timeline",
                button("Explore", lambda: self.navigate(1), "go-next-symbolic")
                if not self.page
                else None,
            )
            if self.page:
                self.controls(c)
                d = viewport(d, self.zoom, self.index, self.filters)
            c.append(timeline(d, self.event))
            if self.page:
                c.append(
                    Gtk.Label(
                        label="Light grey no data · Blue grey idle · Teal kept awake · Purple lock · Dark grey suspended · Amber pause · Rose exclusion",
                        wrap=True,
                        xalign=0,
                        css_classes=["caption", "dim-label"],
                    )
                )
        if self.page == 0:
            pair = Gtk.FlowBox(
                selection_mode=Gtk.SelectionMode.NONE,
                homogeneous=True,
                min_children_per_line=1,
                max_children_per_line=2,
                column_spacing=12,
                row_spacing=12,
            )
            self.body.append(pair)
            for kind, title in [("apps", "Top applications"), ("categories", "Categories")]:
                c = self.section(title, parent=pair)
                items = d["summary"][kind]
                if not items:
                    c.append(text("No activity recorded", "dim-label"))
                for k, v in list(items.items())[:5]:
                    amount = v["duration"] if kind == "apps" else v
                    row = line(
                        k,
                        duration(amount),
                        action=(lambda k=k: self.inspect_app(k)) if kind == "apps" else None,
                    )
                    if kind == "categories":
                        dot = text("●")
                        dot.set_markup(
                            f'<span foreground="{COLORS[(d["categories"].index(k) - 1) % 7]}">●</span>'
                        )
                        row.prepend(dot)
                    else:
                        row.prepend(
                            Gtk.Image.new_from_icon_name(
                                k.removesuffix(".desktop")
                                if Gtk.IconTheme.get_for_display(self.get_display()).has_icon(
                                    k.removesuffix(".desktop")
                                )
                                else {
                                    "Builder": "text-editor-symbolic",
                                    "Console": "utilities-terminal-symbolic",
                                    "Firefox": "web-browser-symbolic",
                                    "Slack": "mail-unread-symbolic",
                                    "Files": "folder-symbolic",
                                }.get(k, "application-x-executable-symbolic")
                            )
                        )
                    c.append(row)
                    c.append(Gtk.ProgressBar(fraction=amount / max(1, d["summary"]["active"])))
            c = self.section(
                "Project activity",
                button("View projects", lambda: self.navigate(4), "go-next-symbolic"),
            )
            for p in sorted(d["projects"], key=lambda p: -p["active"])[:3]:
                c.append(
                    line(
                        p["name"], duration(p["active"]), "Agent coverage " + duration(p["agents"])
                    )
                )
            if not d["projects"]:
                c.append(text("No projects assigned", "dim-label"))
        if self.page in (0, 1, 3):
            self.events()
        if self.page == 2:
            self.applications()
        if self.page == 4:
            self.projects()
        if self.page == 5:
            self.insights()
        if self.page == 6:
            self.settings()
        self.scroll.set_child(
            Adw.Clamp(child=self.body, maximum_size=1080, tightening_threshold=880)
        )

    def inspect_app(self, name):
        self.filters = {"app": name}
        self.zoom, self.index = 1, 0
        self.navigate(1)

    def controls(self, c):
        def move(factor, step):
            self.zoom = max(1, min(1024, int(self.zoom * factor)))
            self.index = min(self.zoom - 1, max(0, int(self.index * factor) + step))
            self.count = 40
            self.render()

        row = box(True)
        for title, icon, factor, step in [
            ("Earlier", "go-previous", 1, -1),
            ("Zoom out", "zoom-out", 0.5, 0),
            ("Zoom in", "zoom-in", 2, 0),
            ("Later", "go-next", 1, 1),
        ]:
            row.append(button(title, lambda f=factor, s=step: move(f, s), icon + "-symbolic"))
        row.append(text(f"{self.index + 1} / {self.zoom}", "caption", True))

        def reset():
            self.filters.clear()
            self.zoom, self.index = 1, 0
            self.render()

        row.append(button("Reset", reset))
        c.append(row)
        grid = Gtk.Grid(column_spacing=8, row_spacing=6, column_homogeneous=True)
        for i, (key, label, values) in enumerate(
            [
                ("app", "Applications", list(self.data["summary"]["apps"])),
                ("category", "Categories", self.data["categories"]),
                ("project", "Projects", [p["name"] for p in self.data["projects"]]),
                (
                    "state",
                    "States",
                    ["active", *STATES, "agents"],
                ),
            ]
        ):
            menu = dropdown(["All " + label, *values], self.filters.get(key))
            menu.set_enable_search(True)
            menu.update_property([Gtk.AccessibleProperty.LABEL], [label])

            def change(widget, _, key=key):
                if widget.get_selected():
                    self.filters[key] = choice(widget)
                else:
                    self.filters.pop(key, None)
                self.count = 40
                self.render()

            menu.connect("notify::selected", change)
            grid.attach(menu, i % 2, i // 2, 1, 1)
        c.append(grid)

    def events(self):
        d = self.data
        items = d["sessions"].copy()
        if self.page == 1:
            view = viewport(d, self.zoom, self.index, self.filters)
            items = view["sessions"] + view["human"]
            c = self.section("Events")
        else:
            c = self.section("Recent agent sessions" if not self.page else "Process lifetimes")
            if self.page:
                from ..timeline import lanes

                c.append(
                    line(
                        "Agent coverage",
                        duration(d["summary"]["agents"]),
                        f"Peak concurrent sessions · {len(lanes(items))}",
                    )
                )
                c.append(
                    line(
                        "Last integration marker",
                        datetime.fromtimestamp(d["last_marker"] / 1000).strftime("%b %d %H:%M")
                        if d["last_marker"]
                        else "None received",
                        "Agent tracking enabled"
                        if d["settings"]["agents"] and d["settings"]["enabled"]
                        else "Tracking disabled",
                    )
                )
                c.append(
                    Gtk.Label(
                        label="Sessions span the life of an agent process and include waits. Inference is unknown. Only explicit wait pairs are measured.",
                        wrap=True,
                        xalign=0,
                    )
                )
        if not items:
            c.append(text("No matching events", "dim-label"))
        items.sort(key=lambda r: (r.get("status") == "running", r["start"]), reverse=True)
        for r in items[: self.count if self.page else 3]:
            info = (
                r["status"] + " · " + r["origin"]
                if "agent" in r
                else state_name("passive")
                if r["state"] == "passive"
                else r["category"] or state_name(r["state"])
            )
            name = r.get("agent") or r.get("app") or state_name(r["state"])
            event_row = line(
                name,
                duration(r["end"] - r["start"]),
                f"{clock(r['start'])} – {clock(r['end'])}  ·  {info}  ·  {r['project'] or 'Unassigned'}",
                lambda r=r: self.event(r),
            )
            if r.get("app"):
                icon = r["app"].removesuffix(".desktop")
                event_row.prepend(
                    Gtk.Image.new_from_icon_name(
                        icon
                        if Gtk.IconTheme.get_for_display(self.get_display()).has_icon(icon)
                        else "application-x-executable-symbolic"
                    )
                )
            c.append(event_row)
        if self.page and len(items) > self.count:

            def more():
                self.count += 40
                self.render()

            c.append(button("Show more", more))

    def event(self, r):
        def stamp(t):
            return datetime.fromtimestamp(t / 1000).astimezone().strftime("%b %d %H:%M:%S %z")

        fields = [
            (f"{stamp(r['start'])} – {stamp(r['end'])} · {duration(r['end'] - r['start'])}", None)
        ]
        if "agent" in r:
            project = dropdown(
                ["Unassigned", *[p["name"] for p in self.data["projects"]]], r["project"]
            )
            if r["origin"] == "local":
                fields.append(("Assign project", project))
            markers = ", ".join(clock(e["at"]) + " " + e["state"] for e in r["markers"])
            self.form(
                r["agent"],
                fields
                + [
                    (
                        f"{r['status']} · exit {r['code'] if r['code'] is not None else 'unknown'} · {r['origin']}\nDevice {r['device']}\nExecution {duration(r['executing'])} · Waiting {duration(r['waiting'])} · Unknown {duration(r['unknown'])}\n{r['project'] or 'Unassigned'} · {r['source'] or 'unknown'}\n{r['id']}\n{markers[:300]}",
                        None,
                    )
                ],
                (
                    lambda: self.load(
                        "assign_agent",
                        id=r["id"],
                        project=choice(project) if project.get_selected() else None,
                    )
                )
                if r["origin"] == "local"
                else None,
            )
        elif r["app"]:
            self.edit_rule(r, True, fields)
        else:
            self.form(state_name(r["state"]), fields)

    def edit_rule(self, r, manual=False, fields=None):
        fields = fields or []
        app = Gtk.Entry(text=r.get("app", ""))
        if not r:
            fields.append(("Application ID", app))
        if r.get("title"):
            fields.append((r["title"], None))
        cat = dropdown(self.data["categories"], r.get("category"))
        project = dropdown(
            ["Unassigned"] + [p["name"] for p in self.data["projects"]], r.get("project")
        )
        fields.extend([("Category", cat), ("Project · " + (r.get("source") or "unknown"), project)])
        exclude = Gtk.CheckButton(active=bool(r.get("excluded")))
        past = Gtk.CheckButton()
        if not manual:
            fields.append(("Exclude from future collection", exclude))
            fields.append(("Also recategorize past records, except manual corrections", past))

        def save():
            args = dict(
                category=choice(cat), project=choice(project) if project.get_selected() else None
            )
            if manual:
                self.load("assign", id=r["id"], **args)
            else:
                self.load(
                    "rule",
                    app=app.get_text(),
                    excluded=exclude.get_active(),
                    past=past.get_active(),
                    **args,
                )

        self.form(r.get("app", "New rule"), fields, save)

    def applications(self):
        c = self.section("Usage and rules", button("New rule", lambda: self.edit_rule({})))
        d = self.data
        rules = {r["app"]: r for r in d["rules"]}
        for k in dict.fromkeys([*d["summary"]["apps"], *rules]):
            r = rules[k]
            v = d["summary"]["apps"].get(k, {"duration": 0, "runs": 0})
            prev = d["previous"]["apps"].get(k, {}).get("duration", 0)
            c.append(
                line(
                    k,
                    duration(v["duration"]),
                    f"{v['runs']} runs · Previous period {duration(prev)} · "
                    + ("Excluded" if r["excluded"] else r["category"]),
                    lambda r=r: self.edit_rule(r),
                )
            )
        if not rules:
            c.append(text("No applications yet", "dim-label"))

    def projects(self):
        def edit(r):
            name = Gtk.Entry(text=r.get("name", ""))
            path = Gtk.Entry(text=" | ".join(r.get("directories", []) or [r.get("path") or ""]))
            description = Gtk.Entry(text=r.get("description", ""))
            color = Gtk.Entry(text=r.get("color", "#3584e4"))
            archived = Gtk.CheckButton(active=bool(r.get("archived")))
            self.form(
                "Project",
                [
                    ("Name", name),
                    ("Description", description),
                    ("Color (#RRGGBB)", color),
                    ("Absolute directories separated by |", path),
                    ("Archived", archived),
                ],
                lambda: self.load(
                    "project",
                    name=name.get_text(),
                    path=None,
                    extra=[x.strip() for x in path.get_text().split("|") if x.strip()],
                    description=description.get_text(),
                    color=color.get_text(),
                    archived=archived.get_active(),
                    old=r.get("name"),
                ),
            )

        c = self.section(
            "Project activity",
            button("New project", lambda: edit({}), style="suggested-action"),
        )
        if not self.data["projects"]:
            c.append(text("Create a project to group related activity.", "dim-label"))
        from collections import defaultdict

        grouped = defaultdict(list)
        for r in self.data["human"] + self.data["sessions"]:
            grouped[r["project"]].append(r)
        for p in self.data["projects"]:
            dot = text("●")
            dot.set_markup(f'<span foreground="{p["color"]}">●</span>')
            row = line(
                ("Archived · " if p["archived"] else "") + p["name"],
                duration(p["weekly"]) + " · last 7 days",
                p["description"] or "No description",
            )
            row.prepend(dot)
            c.append(row)
            c.append(
                line(
                    p["name"],
                    duration(p["active"]),
                    f"Agents {duration(p['agents'])} · Overlap {duration(p['overlap'])} · {p['path'] or 'No directory'}",
                    lambda p=p: edit(p),
                )
            )
            for r in grouped[p["name"]][:12]:
                if r["project"] == p["name"]:
                    c.append(
                        line(
                            "    " + clock(r["start"]) + "   " + (r.get("agent") or r.get("app")),
                            duration(r["end"] - r["start"]),
                            action=lambda r=r: self.event(r),
                        )
                    )

    def insights(self):
        d = self.data
        s = d["summary"]
        patterns = d["patterns"]
        days = patterns["days"]
        sampled = sum(1 for r in days.values() if r["observed"])
        c = self.section(
            "Activity calendar",
            button(
                "Last 28 days", lambda: self.select_range(self.day - timedelta(days=27), self.day)
            ),
        )
        c.append(
            Gtk.Label(
                label=f"{sampled} of {len(days)} dates with active or idle samples. Missing time limits comparisons. Select a date to inspect it.",
                wrap=True,
                xalign=0,
            )
        )
        grid = Gtk.Grid(row_spacing=4, column_spacing=4, column_homogeneous=True)
        for i, name in enumerate(["M", "T", "W", "T", "F", "S", "S"]):
            grid.attach(Gtk.Label(label=name, css_classes=["caption", "dim-label"]), i, 0, 1, 1)
        peak = max(r["active"] for r in days.values()) or 1
        for key, r in days.items():
            day = date.fromisoformat(key)

            def select(day=day):
                self.select_range(day, day)
                self.navigate(1)

            cell = button(
                day.strftime("%b %-d") if day.day == 1 else str(day.day), select, style=""
            )
            hint = (
                key
                + " · "
                + (
                    duration(r["active"]) + " active · " + duration(r["overlap"]) + " overlap"
                    if r["observed"]
                    else "No samples"
                )
            )
            cell.set_tooltip_text(hint)
            cell.update_property([Gtk.AccessibleProperty.LABEL], [hint])
            if r["active"]:
                cell.add_css_class("suggested-action")
                cell.set_opacity(0.6 + 0.4 * r["active"] / peak)
            elif not r["observed"]:
                cell.set_label("· " + str(day.day))
            grid.attach(
                cell, day.weekday(), 1 + ((day - self.first).days + self.first.weekday()) // 7, 1, 1
            )
        c.append(grid)
        c = self.section("Work patterns")
        c.append(
            line(
                "Daily average",
                duration(s["active"] // sampled if sampled else None),
                "Dates with active or idle samples",
            )
        )
        c.append(line("Longest continuous activity", duration(s["continuous"])))
        c.append(line("Average application run", duration(s["mean_run"])))
        for name, values, labels in [
            ("Hours", patterns["hours"], [f"{i:02}:00" for i in range(24)]),
            ("Weekdays", patterns["weekdays"], ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]),
        ]:
            peak = max(values)
            if peak:
                c.append(
                    line(
                        name,
                        labels[values.index(peak)],
                        "Most observed active time · " + duration(peak),
                    )
                )
                bars = box(True, 3)
                for label, value in zip(labels, values, strict=True):
                    bar = Gtk.ProgressBar(
                        orientation=Gtk.Orientation.VERTICAL,
                        inverted=True,
                        hexpand=True,
                        fraction=value / peak,
                    )
                    bar.set_tooltip_text(label + " · " + duration(value))
                    bar.update_property([Gtk.AccessibleProperty.LABEL], [bar.get_tooltip_text()])
                    bars.append(bar)
                c.append(bars)
                axis = box(True, 0)
                axis.set_homogeneous(True)
                for tick in ["00", "04", "08", "12", "16", "20"] if name == "Hours" else labels:
                    axis.append(Gtk.Label(label=tick, css_classes=["caption", "dim-label"]))
                c.append(axis)
        c = self.section("Usage trends")
        controls = box(True)
        periods = dropdown(["Day", "Week", "Month"])
        apps = dropdown(["All applications", *list(s["apps"])[:12]])
        controls.append(periods)
        controls.append(apps)
        c.append(controls)
        chart = box()
        c.append(chart)

        def update(*_):
            while chart.get_first_child():
                chart.remove(chart.get_first_child())
            series = trends(days, choice(periods), choice(apps) if apps.get_selected() else None)
            maximum = max(series.values()) or 1
            for key, v in series.items():
                row = box(True)
                row.append(text(key))
                row.append(
                    Gtk.ProgressBar(fraction=v / maximum, hexpand=True, valign=Gtk.Align.CENTER)
                )
                row.append(text(duration(v)))
                if choice(periods) == "Day" and not apps.get_selected():
                    row.append(text(duration(days[key]["overlap"]) + " overlap", "caption"))
                chart.append(row)

        periods.connect("notify::selected", update)
        apps.connect("notify::selected", update)
        update()
        c = self.section("Compared with previous period")
        for k in ("active", "idle", "agents", "overlap"):
            c.append(
                line(k.capitalize(), duration(s[k]), "Previous  " + duration(d["previous"][k]))
            )
        c.append(
            line(
                "Application switches",
                str(s["switches"]),
                f"{s['rate']} per active hour" if s["rate"] is not None else "No active time",
            )
        )
        c.append(line("Longest uninterrupted run", duration(s["longest"])))
        for k in dict.fromkeys([*s["apps"], *d["previous"]["apps"]]):
            c.append(
                line(
                    k,
                    duration(s["apps"].get(k, {}).get("duration", 0)),
                    "Previous  " + duration(d["previous"]["apps"].get(k, {}).get("duration", 0)),
                )
            )

    def settings(self):
        cfg = self.data["settings"]
        c = self.section(
            "Tracking", button("Pause" if cfg["enabled"] else "Enable", self.toggle_tracking)
        )
        for key, title in [
            ("desktop", "Desktop collection"),
            ("agents", "Agent sessions"),
            ("titles", "Save window titles (sensitive)"),
        ]:
            row = line(title, "")
            switch = Gtk.Switch(active=cfg[key], valign=Gtk.Align.CENTER)
            switch.update_property([Gtk.AccessibleProperty.LABEL], [title])
            switch.connect(
                "notify::active",
                lambda w, _, key=key: self.load("configure", key=key, value=w.get_active()),
            )
            row.append(switch)
            c.append(row)

        def number(key, title, low, high):
            n = Gtk.SpinButton.new_with_range(low, high, 1)
            n.set_value(cfg[key])
            self.form(
                title,
                [("Value", n)],
                lambda: self.load("configure", key=key, value=n.get_value_as_int()),
            )

        for key, title, low, high in [
            ("timeout", "Idle timeout in seconds", 10, 3600),
            ("retention", "Retention in days · 0 keeps all", 0, 3650),
        ]:
            c.append(
                line(
                    title,
                    str(cfg[key]),
                    action=lambda k=key, t=title, lo=low, hi=high: number(k, t, lo, hi),
                )
            )
        c.append(button("Application rules and exclusions", lambda: self.navigate(2)))

        def category():
            name = Gtk.Entry()
            self.form(
                "New category",
                [("Name", name)],
                lambda: self.load("category", name=name.get_text()),
            )

        c.append(button("Add category", category))
        if not self.demo:
            enabled = self.startup_status == "enabled"
            c.append(
                line(
                    "Start service on login",
                    self.startup_status,
                    action=lambda: self.load("startup", enabled=not enabled),
                )
            )
        c = self.section("Manage local history")

        def dates(export):
            a, b = Gtk.Entry(text=str(self.first)), Gtk.Entry(text=str(self.day))
            fields = [("First date (YYYY-MM-DD)", a), ("Last date (inclusive)", b)]
            if export:
                path = Gtk.Entry()
                fmt = dropdown(["json", "csv"])
                fields.extend(
                    [("New file path · may contain sensitive titles", path), ("Format", fmt)]
                )
                self.form(
                    "Export history",
                    fields,
                    lambda: self.load(
                        "export",
                        first=a.get_text(),
                        last=b.get_text(),
                        path=path.get_text(),
                        fmt=choice(fmt),
                    ),
                    "Export",
                )
            else:
                self.form(
                    "Delete activity and sessions in this range?",
                    fields,
                    lambda: self.load(
                        "delete", first=a.get_text(), last=b.get_text(), confirm="DELETE RANGE"
                    ),
                    "Delete",
                )

        if not self.demo:
            c.append(button("Export JSON or CSV", lambda: dates(True)))
        c.append(button("Delete date range", lambda: dates(False), style="flat error"))
        c.append(
            button(
                "Erase all data",
                lambda: self.form(
                    "Erase all DayTrace data?",
                    [
                        (
                            "Removes all history, projects, rules, preferences and device identity. Tracking will pause. Existing exports and the login service are unchanged.",
                            None,
                        )
                    ],
                    lambda: self.load("delete", confirm="DELETE ALL"),
                    "Delete",
                ),
                style="flat error",
            )
        )
        c = self.section("About DayTrace")
        c.append(button("Getting started", self.welcome))
        c.append(line("Version", __version__, "GNOME collector · " + self.data["collector"]))
        c.append(text("Local only · No accounts or telemetry", "dim-label"))


def launch(demo=False):
    app = Adw.Application(application_id="io.github.daytrace.DayTrace" + ("Demo" if demo else ""))

    def activate(a):
        win = a.get_active_window() or Window(a, demo)
        win.present()

    app.connect("activate", activate)
    return app.run([])
