# DayTrace 0.2.0 RC2 · public beta

DayTrace is a local Linux activity tracker for developers. Compare foreground intervals, idle time, projects and explicitly wrapped coding processes. Explore the timeline and date ranges without an account. This prerelease adds Ubuntu packaging, standalone extension distribution, local installation fixes and privacy-safe diagnostics.

## Try it

Back up existing data first. Download SHA256SUMS and the package for your system into a clean folder. Require OK from `sha256sum --ignore-missing -c SHA256SUMS`. Packages are unsigned.

- Fedora 44 target — `sudo dnf install ./daytrace-0.2.0-0.2.rc2.fc44.noarch.rpm`
- Ubuntu 26.04 target — `sudo apt install ./daytrace_0.2.0rc2-1_all.deb`
- Local archive — use daytrace-0.2.0rc2.tar.gz with the [setup guide](https://github.com/dexter-ifti/daytrace/blob/main/docs/USER_SETUP_GUIDE.md).

Desktop installs include the extension. Log out and back in, run `daytrace service start` and open DayTrace. Review exclusions, enable DayTrace in Extensions and opt in with `daytrace resume`. Fresh profiles start paused. Old profiles keep consent. Switch applications, wait 15 seconds, run `daytrace doctor` and refresh Timeline. Pause with `daytrace pause`.

## Evidence and open gates

Fedora 44 and Ubuntu 26.04 x86_64 container installation, removal and reinstall passed. Ubuntu 24.04 arm64 synthetic GTK, GJS doubles, local upgrades from 0.1 RC1 and 0.2 RC1 and retained history tested. Stock Shell 46 is incompatible. Targets require GNOME 49–51 on Wayland. [Verification record](https://github.com/dexter-ifti/daytrace/blob/main/docs/phase-3-progress.md). Package checks cannot establish native desktop compatibility.

Native Shell discovery, panel, notifications, idle/lock/suspend, long runs, live vendor hooks and real SSH remain unverified. An earlier GDK assertion remains unexplained. Browser collection is unavailable. SFTP requires an explicit export. Process lifetime can include waits. Restart can interrupt wrappers. Unknown gaps remain unknown. Pauses close on resume or clean stop. Large synchronous reports can delay ingestion or exceed IPC limits. Over 8,000 desktop rows suppresses individual detail. Comparisons can cover partial periods. Restore requires a readable paused service and trusted same-schema snapshot. Copies survive erase and retention.

Please [test](https://github.com/dexter-ifti/daytrace/blob/main/docs/BETA_TESTING.md) and [report successes or failures](https://github.com/dexter-ifti/daytrace/issues/new/choose). Review `daytrace doctor --export diagnostics.json` before sharing. Never attach private histories or provider logs.
