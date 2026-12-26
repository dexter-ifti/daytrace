# DayTrace design and scope

Understand where your development time actually goes.

For individual developers, freelancers and remote workers the first release records opt-in GNOME foreground use, idle transitions and explicitly wrapped coding processes. Compare days, label apps, correct individual records, link projects and transfer agent metadata by hand. Retain, export or erase history privately. No account, ratings, input streams, content inspection, browser scraping, cloud sync, team monitoring or inference estimation. A browser is unclassified until assigned. Website attribution needs a future trustworthy opt-in source.

## Components and data

GNOME Shell → bounded local JSON requests → per-user service → SQLite. GTK, CLI and wrappers share this API. The service serializes mutations. Collectors send current state, including periodic liveness, so reconnect needs no replay. Use UTC epoch milliseconds and half-open ranges throughout. Compare monotonic elapsed time with wall time. Break continuity on clock steps, lost contact or suspend. A missing end leaves only the last observed time. Never backfill a gap. Each application has a category, optional project and exclusion rule. Intervals snapshot attribution and allow corrections. Agent IDs link independent lifecycle events and project labels. Imported sessions retain device identity. Preferences and schema version live alongside history.

## Measurement contract

Reporting uses the machine's local calendar at query time, including short and long days. Clip every observation to the selected range. A week is seven consecutive dates ending on the chosen date. Active is observed foreground time before the idle threshold, idle is time after that threshold until activity returns. Locked, paused, unavailable and excluded time is unmeasured. Rank apps and categories by active duration. Count contiguous runs of the same app as sessions. A switch is a touching change of app, reported as a count and per active hour. Longest is the longest such run without gaps or idle. Compare against the preceding equal number of calendar dates.

Agent session duration is observed wall time per process, including waits. Aggregate agent coverage is the union across processes. Overlap intersects that union with active time. Never add streams. Projects use the same calculations with each stream filtered independently. Unknown project or waiting time stays unknown. No measurement implies productivity or actual model computation.

## Discovery and gates

Development host Ubuntu 24.04 ARM64, Python 3.12.3, SQLite, PyGObject and systemd user manager. No GNOME Shell, Wayland or X11 login. GTK 4 and Adwaita 1.5, GJS 1.80 and RPM 4.18 available via isolated Ubuntu packages. Xvfb permits UI tests. Fedora GNOME Wayland is the intended native target, pending live verification. Other desktops have no collector. CLI and daemon can run independently.

[ActivityWatch](https://docs.activitywatch.net/en/latest/faq.html) separates watchers and exposes browser-specific capabilities. [Focused Window D-Bus](https://extensions.gnome.org/extension/5592/focused-window-d-bus/) illustrates the need for compositor access. DayTrace avoids exposing window titles on a public bus. Use [Mutter focus](https://mutter.gnome.org/meta/method.Display.get_focus_window.html), [Shell mapping](https://gnome.pages.gitlab.gnome.org/gnome-shell/shell/class.WindowTracker.html) and [idle watches](https://mutter.gnome.org/meta/method.IdleMonitor.add_idle_watch.html). Mapping can be heuristic and idle inhibitors may affect events. Check version-specific sources before registration. Follow [extension lifecycle rules](https://gjs.guide/extensions/review-guidelines/review-guidelines.html).

## Threats and verification

Other users, malformed imports, hostile peers, unexpected crashes and sensitive titles are in scope. Restrict paths and peer identity, validate fields and size, use transactions, omit content at source and test exclusions at rest. Same-user malware, root, disk forensics, backups and dishonest imported metadata are outside the trust boundary. No encryption claim. Verify with deterministic clocks, temporary databases, Unix sockets, synthetic children, simulated compositor events, Xvfb, staged installs and native acceptance runs. Measure resource use separately from correctness.
