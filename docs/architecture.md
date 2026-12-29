# DayTrace design and scope

Understand where your development time actually goes.

For individual developers, freelancers and remote workers DayTrace records opt-in GNOME foreground use, idle transitions and explicitly wrapped coding processes. Compare days, label apps, correct individual records, link projects and transfer agent metadata by hand. Retain, export or erase history privately. No account, ratings, input streams, content inspection, browser scraping, cloud sync, team monitoring or inference estimation. A browser is unclassified until assigned. Website attribution needs a future trustworthy opt-in source.

## Components and data

GNOME Shell → bounded local JSON requests → per-user service → SQLite. GTK, CLI and wrappers share this API. The service serializes mutations. Collectors send current state, including periodic liveness, so reconnect needs no replay. Use UTC epoch milliseconds and half-open ranges throughout. Compare monotonic elapsed time with wall time. Break continuity on clock steps, lost contact or suspend. A missing end leaves only the last observed time. Never backfill a gap. Suspend is recorded only when the kernel boottime and monotonic clocks agree with the wall clock about its length. Each application has a category, optional project and exclusion rule. Intervals snapshot attribution and allow corrections. Agent IDs link independent lifecycle events and project labels. Imported sessions retain device identity. Preferences and schema version live alongside history.

## Measurement contract

Reporting uses the machine's local calendar at query time, including short and long days. Clip every observation to the selected range. A week is seven consecutive dates ending on the chosen date. Active is observed foreground time up to the last input. Once input has been absent for the idle threshold, idle runs from that last input until activity returns. If an application holds a session idle inhibitor, as calls and video players do, the same period is passive instead and keeps its application. Passive says only that the screen was kept awake. It is never counted as active or as attention. Locked, suspended, paused and excluded periods are separate. Unavailable coverage after the first retained observation is unknown. Earlier time was never tracked and is not counted. Rank apps and categories by active duration. Count contiguous runs of the same app as sessions. A switch is a touching change of app, reported as a count and per active hour. Longest is the longest such run without gaps or idle. Compare against the preceding equal number of calendar dates.

Agent session duration is observed wall time per process, including waits. A session does not span suspend. Aggregate agent coverage is the union across processes. Overlap intersects that union with active time. Never add streams. Projects use the same calculations with each stream filtered independently. Unknown project or waiting time stays unknown. No measurement implies productivity or actual model computation.

## Discovery and gates

Development host Ubuntu 24.04 ARM64, Python 3.12.3, SQLite, PyGObject and systemd user manager. No GNOME Shell, Wayland or X11 login. GTK 4 and Adwaita 1.5, GJS 1.80 and RPM 4.18 available via isolated Ubuntu packages. Xvfb permits UI tests. Fedora GNOME Wayland is the intended native target, pending live verification. Other desktops have no collector. CLI and daemon can run independently.

[ActivityWatch](https://docs.activitywatch.net/en/latest/faq.html) separates watchers and exposes browser-specific capabilities. [Focused Window D-Bus](https://extensions.gnome.org/extension/5592/focused-window-d-bus/) illustrates the need for compositor access. DayTrace avoids exposing window titles on a public bus. Use [Mutter focus](https://mutter.gnome.org/meta/method.Display.get_focus_window.html), [Shell mapping](https://gnome.pages.gitlab.gnome.org/gnome-shell/shell/class.WindowTracker.html) and [idle watches](https://mutter.gnome.org/meta/method.IdleMonitor.add_idle_watch.html). Mapping can be heuristic and idle inhibitors may affect events. Check version-specific sources before registration. Follow [extension lifecycle rules](https://gjs.guide/extensions/review-guidelines/review-guidelines.html).

## Threats and verification

Other users, malformed imports, hostile peers, unexpected crashes and sensitive titles are in scope. Restrict paths and peer identity, validate fields and size, use transactions, omit content at source and test exclusions at rest. Same-user malware, root, disk forensics, backups and dishonest imported metadata are outside the trust boundary. No encryption claim. Verify with deterministic clocks, temporary databases, Unix sockets, synthetic children, simulated compositor events, Xvfb, staged installs and native acceptance runs. Measure resource use separately from correctness.

## Collector protocol v1

One UTF-8 JSON line per connection under $XDG_RUNTIME_DIR/daytrace/service.sock, at most 64 KiB, five second deadline. Each request carries integer v=1 and op. Replies contain data or a safe error. Observe sends state (active, none, idle or locked), app and title (nullable), and tick (Linux monotonic ms). Reply carries permissions, exclusions and threshold. Heartbeat every 10 seconds, coalesce changes during outstanding I/O. Threshold changes take effect on the next exchange. A gap over 30 seconds or a wall/monotonic difference of 1.5 seconds breaks continuity.

Shell 49, 50 and 51 are targeted, based on [49 screen shield and monitor use](https://github.com/GNOME/gnome-shell/blob/49.0/js/ui/screenShield.js), [50 idle](https://github.com/GNOME/mutter/blob/50.0/src/meta/meta-idle-monitor.h), [51 window tracking](https://github.com/GNOME/gnome-shell/blob/51.0/src/shell-window-tracker.h) and the corresponding loginManager and screenShield sources. Test on Fedora with `gnome-shell --version`, `gnome-extensions enable daytrace@daytrace.local`, `daytrace resume` and `daytrace doctor`. Switch, minimize, close, let idle expire, unlock, suspend and resume. Check gaps, restart the service, disable and re-enable twice. Confirm no callbacks remain in `journalctl --user -b`. GJS simulation covers the acquisition function, live socket and extension lifecycle with fake Shell objects. Compositor behavior still needs a live session.

## Operating limits

Requests time out after five seconds, with at most 32 concurrent handlers. The reply ceiling is 8 MiB. Reports reject oversized input sets (10,000 sessions, 20,000 markers, 2,000 projects, 5,000 apps, 500 categories). History export supports 20,000 records per stream per request. Use smaller dates for large exports. Local service ownership is guarded by locks in both data and runtime directories. Current reports end at the latest committed checkpoint. Refresh after a heartbeat for ongoing activity.

## Phase 2 checkpoint contract

Schema 2 migrates schema 1 in place. A legacy application record is active and a legacy null application means idle. Existing holes stay unknown. Intersect half-open states active, idle, locked, paused, excluded and unknown with the requested range. Count uncovered elapsed time as unknown, never future time. A paused record is a service control interval between an explicit pause and resume or clean stop, without any desktop identifier. A fresh disabled install records nothing. Unconfirmed pauses after a crash stay unknown.

Protocol 1 accepts excluded without app or title and an optional boolean reset on observe. A reconnect must set reset to discard continuity. None means unknown. Shutdown, edits and broken clocks never extend focus. Lost checkpoints may undercount. Transactions restore the in-memory cursor on failure. A duplicate start for an identical running agent or end with identical exit code is safe. Beats compare elapsed and monotonic clocks. Legacy time ranges are interpreted in the daemon's current local timezone. Restart clients and service after timezone changes if the runtime caches local rules.

Report adds measured_until and dense. The latter replaces the original 100,000-row rejection for desktop ranges. Above 8,000 selected intervals, application and project metrics stream from SQLite and human details are omitted. The 8 MiB reply ceiling still applies to very large labels, markers and catalogs.

## History definitions

Patterns split observed time across local dates and hours, combining repeated hours and leaving skipped hours empty. Daily samples count dates with active or idle observations. The daily average divides measured active time by that sample count. Partial dates can depress the average. No extrapolation or productivity ranking. Continuous activity may cross touching app changes. A continuous application run cannot. Day, Monday-week and month buckets use just the selected dates. The trend selector offers the twelve leading apps to bound report size. Overall app rankings remain complete. The calendar uses relative intensity within the selection. Dotted cells lack samples. Inspect the tooltip or accessible label for the date and measured overlap.

Schema 3 adds project metadata and canonical directory ownership. Project accepts extra (up to 15 additional paths), color, description and archived. Existing path remains a compatible first directory. Approved paths resolve symlinks when saved. Exact duplicates fail, and longest component prefix wins. A single application ID has one future rule. Archive removes automatic matches while retaining history. Explicit agent labels take precedence and are mutually exclusive with directory mode. Assign and assign_agent mark manual corrections. Weekly totals cover the seven dates ending with the selection. Project rows show at most twelve event examples.

The icon menu requests indicator only on opening or after a control action. Its snapshot contains enabled, desktop, active milliseconds today and running session count with fresh checkpoints. It reuses the private asynchronous socket and cancels pending UI updates on disable. No additional polling. Follow the [GJS development guide](https://gjs.guide/extensions/development/creating.html) for nested testing. On each target Shell version verify icon placement, launcher lookup, lock visibility, restart with menu open and closed, repeated enable/disable and journal cleanliness. Only API doubles and transport were tested here.

## Protocol 1 additions by operation

All new calls use the existing envelope and service transaction. Indicator returns aggregate status. Integrations returns the last received lifecycle timestamps. Agent accepts the additional point states documented in the [adapter guide](agents.md). Devices supports list, add, remove and failed. Receive accepts an optional alias and a final batch flag. Goals supports list, add and remove. Alerts claims eligible thresholds for the current period. Database actions and deliberate restore are described in [privacy](privacy.md). The report includes patterns, goals, project metadata and a dense flag. The human rows carry explicit states. Update the UI, Shell extension and service together.

## Schema 6 and idle correction

Schema 6 rebuilds the activity table to allow the states passive and suspended. It changes no existing record, so history from before the upgrade keeps its overstated active time and unknown sleep. Snapshots from schema 5 cannot be restored into schema 6.

Observe accepts an optional idle field, the integer milliseconds since the last input, sent with idle and passive. On entering idle the service moves the end of touching active, unknown and excluded intervals back to that input. On entering passive it moves only intervals of the same application. It never crosses a gap or a locked, suspended, paused, idle or passive interval. Passive requires an app, follows its exclusion and category rule, and is never sent by an older extension. The extension reads the InhibitedActions bit mask of org.gnome.SessionManager. It does not read which application asked or why.

The service compares CLOCK_BOOTTIME with CLOCK_MONOTONIC on each observation. A suspend is stored when recording was running beforehand, awake time since the last observation is at most 30 seconds, and all three clocks agree within 1.5 seconds. Power off, lost contact and disagreeing clocks stay unknown.

Report adds measured_from, and passive and suspended totals. Rule accepts an optional past flag that also updates the category of stored intervals for that application, except manual corrections. Agent accepts pid with agent and a marker state in place of id. See the [adapter guide](agents.md). Session status ended means the process was seen to exit without an exit code. Update the service, extension, UI and any machine that imports sessions together.
