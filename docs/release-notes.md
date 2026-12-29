# DayTrace 0.2.0 RC3 · public beta

DayTrace is a local Linux activity tracker for developers. This release corrects how time away from the keyboard is measured and records coding agents however you start them.

## What changed

- **Idle starts at your last input.** The idle threshold is no longer counted as active time.
- **Calls and videos are shown as Kept awake** when you give no input but an application holds the screen on.
- **Sleep is shown as Suspended.** Time before DayTrace first recorded anything no longer counts as unknown, and what remains is labelled No data.
- **Claude Code and Codex sessions no longer need the wrapper.** Run `daytrace integrations setup claude` or `daytrace integrations setup codex` once. Run it again if you set up hooks in RC2, because the old commands are replaced.
- **`daytrace run` always runs your command**, even if tracking is unavailable, and continues in a new session after sleep.
- **Category rules can update past records**, except your manual corrections.

## Before you upgrade

History moves to a new format, schema 6. Existing records are kept unchanged, so earlier days keep their old totals. RC2 cannot open an upgraded database and its snapshots cannot be restored into RC3. Run `daytrace pause` and stop the service, then copy the data directory. Log out and back in after installing so GNOME loads the new extension. Update machines that import sessions first.

## Try it

Back up existing data first. Download SHA256SUMS and the package for your system into a clean folder. Require OK from `sha256sum --ignore-missing -c SHA256SUMS`. Packages are unsigned.

- Fedora 44 target — `sudo dnf install ./daytrace-0.2.0-0.3.rc3.fc44.noarch.rpm`
- Ubuntu 26.04 target — `sudo apt install ./daytrace_0.2.0rc3-1_all.deb`
- Local archive — use daytrace-0.2.0rc3.tar.gz with the [setup guide](https://github.com/dexter-ifti/daytrace/blob/main/docs/USER_SETUP_GUIDE.md).

Desktop installs include the extension. Log out and back in, run `daytrace service start` and open DayTrace. Review exclusions, enable DayTrace in Extensions and opt in with `daytrace resume`. Fresh profiles start paused. Old profiles keep consent. Switch applications, wait 15 seconds, run `daytrace doctor` and refresh Timeline. Pause with `daytrace pause`.

## Evidence and open gates

RC2 recorded foreground activity, idle and lock periods over several days on real GNOME Wayland hardware. Installation, removal and reinstall pass in Fedora 44 and Ubuntu 26.04 x86_64 containers. Automated tests cover the GTK app, a simulated Shell, and upgrades that keep history. Claude Code hooks were checked with the real command-line tool, offline.

Not yet confirmed on a real desktop: Kept awake, Suspended, the corrected idle start, Codex hooks, and agents started from desktop applications. Notifications, long unattended runs and real SSH transfer also remain open. Targets require GNOME 49–51 on Wayland. Stock Ubuntu 24.04 has Shell 46, which is incompatible. Browser collection is unavailable. Agent time is process lifetime and includes waits. More than 8,000 desktop rows suppresses individual detail. Backups and exports survive erase and retention.

Please [test](https://github.com/dexter-ifti/daytrace/blob/main/docs/BETA_TESTING.md) and [report successes or failures](https://github.com/dexter-ifti/daytrace/issues/new/choose). Review `daytrace doctor --export diagnostics.json` before sharing. Never attach private histories or provider logs.
