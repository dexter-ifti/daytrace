# Test DayTrace 0.2.0 RC6

We need successful installs as well as failures. Use a disposable GNOME Wayland login, synthetic projects and harmless test apps. Leave titles off. Use [Quickstart](../QUICKSTART.md) or the [full setup guide](USER_SETUP_GUIDE.md). Back up any existing profile first. Skip anything unsafe or unavailable.

## Before you start

Record the distribution and version, architecture (`uname -m`), Shell version (`gnome-shell --version`), session (`echo "$XDG_SESSION_TYPE"`), DayTrace version and installation method. Note fresh install or upgrade and previous version. Never share a personal database, raw status output, agent logs or an unreviewed screenshot.

## Copy this list into a compatibility report

Mark each item pass, fail or untested. Include unexpected results and the first step that failed.

- [ ] **Install** — Check SHA256SUMS. Confirm package installation does not start collection. Verify the launcher and new profile's paused state.
- [ ] **Start** — Run `daytrace service start`, open DayTrace from Activities and run `daytrace doctor`. Expect running and database ok.
- [ ] **Extension** — Sign out and back in, start the service again if needed and enable DayTrace in Extensions. Check the indicator and connected collector. Disable and re-enable. Check for duplicate indicators.
- [ ] **Switch apps** — Opt in with `daytrace resume`. Switch between two harmless apps for 15 seconds each. Refresh Timeline with Ctrl+R. Look for both IDs in order.
- [ ] **Idle** — Note your idle threshold, leave input untouched beyond it and return. Check that idle starts at your last input, not at the threshold.
- [ ] **Call or video** — Join a call or play a video and leave input untouched beyond the threshold. Expect Kept awake with that application.
- [ ] **Lock and unlock** — Lock for a minute. Confirm the panel hides personal details and no foreground work is attributed to the locked interval.
- [ ] **Suspend and resume** — Save work first. Check for reconnection and a Suspended interval of the right length.
- [ ] **Restart** — Run `systemctl --user restart daytrace.service`. Allow 30 seconds. Confirm recovery, prior consent and no invented events during the gap.
- [ ] **Reboot** — Enable tracking with the login option ticked, restart the computer and log in. Switch apps without starting anything by hand. Expect new Timeline records.
- [ ] **Agents** — With agent tracking allowed run `daytrace run --agent example -- sleep 15`. Verify one short process lifetime in AI Agents. Run `daytrace integrations setup claude` or `codex`, start that agent without the wrapper and check for its session.
- [ ] **Remote** — Optional. Use the guide's explicit export and SFTP import on two trusted test accounts. Repeat the same import and check for duplicates.
- [ ] **Today** — Compare Overview with Timeline, including idle and gaps with no data. Assign a synthetic project and verify its dashboard. Overlapping agent time must not inflate foreground totals.
- [ ] **History** — Navigate to a previous day and back. Try a multi-day range and compare Insights. Check that a day with no records stays empty.
- [ ] **Privacy** — Exclude a test app, switch to it and check new records. Run `daytrace pause` and verify further switches are absent. Test erasure only on disposable data.
- [ ] **Resources** — Compare CPU and memory at idle and during switching with the extension enabled and disabled. Use System Monitor. Report approximate changes and duration, never a full process list.
- [ ] **Removal** — Follow the guide. Confirm launcher, service and bundled extension disappear after a new login. Reinstall and verify retained test history unless erased. Clean up test data and any exports.

## Send feedback

[Open a compatibility report](https://github.com/dexter-ifti/daytrace/issues/new?template=compatibility.yml) even if every test passed. For a reproducible failure [file a bug](https://github.com/dexter-ifti/daytrace/issues/new?template=bug.yml). Include expected and observed behavior. Optionally run `daytrace doctor --export diagnostics.json` and review every field before sharing. Report sensitive issues [privately](../SECURITY.md).
