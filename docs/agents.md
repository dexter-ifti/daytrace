# Agent observations

Start the service and opt in with `daytrace resume`. Then choose hooks, the wrapper, or both.

## Hooks, for Claude Code and Codex

```
daytrace integrations setup claude
daytrace integrations setup codex
```

After this, sessions are recorded however the agent is started, including by an editor or desktop application that loads your user settings. Run setup again after upgrading. It replaces the earlier commands, which recorded nothing outside the wrapper. `daytrace integrations doctor` reports those as outdated.

The first hook opens a session for the provider process that ran it. The service then checks every ten seconds that the process is alive, using only its process ID, short name and start time from /proc. Arguments, environment and hook payloads are never read. An agent left open but unused still counts, because this measures process lifetime. An application that serves many threads from one process appears as one session. The end is accurate to about ten seconds and has no exit code. Sleep, a stall or a service restart closes the session. After sleep a new one starts at once, otherwise at the next hook. Hooks need daytrace on the PATH of the application that starts the agent. Containers with their own process namespace are not supported.

## Wrapper, for any command

Run any executable explicitly.

```
daytrace run --agent codex --project resourcepilot -- codex
daytrace run --agent claude --project daytrace -- claude
daytrace run --agent build -- sh -c 'sleep 5'
```

The command always runs. If tracking is unavailable the wrapper says so and tries again every ten seconds. A pause, loss of service, sleep or 30-second gap closes the session without terminating the child, and a new session starts once tracking is available. Markers belong to the first session only. IDs are random UUIDs, separate from vendor session IDs. Terminal descriptors are inherited, direct child reaped, signals forwarded and negative signal codes mapped to 128+signal for the shell. A detached descendant is outside the measurement. Duration includes startup and all waiting. No inference or billing data is available.

## Optional adapters

[Codex hooks](https://developers.openai.com/codex/hooks) in ~/.codex/hooks.json and [Claude Code hooks](https://code.claude.com/docs/en/hooks) in ~/.claude/settings.json support these commands. Merge the following only if desired. Review and approve hooks following provider guidance. Do not replace existing settings.

```json
{"hooks":{
  "UserPromptSubmit":[{"hooks":[{"type":"command","command":"daytrace mark submitted --agent claude </dev/null"}]}],
  "Stop":[{"hooks":[{"type":"command","command":"daytrace mark stopped --agent claude </dev/null"}]}]
}}
```

Use the matching agent name in each file. Inside the wrapper, markers use only DAYTRACE_SESSION. No stdin, file parsing, responses, arguments or environment dumps. Submission and stop are point observations, never treated as proof of waiting. For a custom agent explicitly call `daytrace mark waiting` and `daytrace mark continued` at actual wait boundaries. Only paired markers count. Protocol v1 op agent takes id, state, and only for start, agent and nullable project, or for end, integer code. Send beat every 10 seconds. Test hooks with synthetic commands before enabling. No provider account was used to test delivery.

Use `--directory` instead of `--project NAME` to explicitly allow the service to match the current directory against the longest saved project path prefix on component boundaries. Only the resolved project and attribution source are saved on the session. Unmatched directories remain unassigned.

## Remote collection

Install the headless service on both machines. Start it and explicitly enable tracking on the source. Wrap commands there. Collect from the destination over an existing trusted SSH connection.

```
ssh my-vps '~/.local/bin/daytrace sessions export -' | daytrace sessions import -
```

Or use `daytrace sessions export transfer.json`, copy securely and run `daytrace sessions import transfer.json`. No network listener or background synchronization. JSON version 1 carries only finished or interrupted local sessions. Update the destination first, since older versions reject the ended status used for hook sessions. Each includes device and session UUIDs, UTC millisecond start/end, agent label, project label, status and exit code. Use non-sensitive labels. Review files before importing. Identity is descriptive, not authenticated. Same-name projects merge. Remote sessions are never re-exported. Repeats are ignored and conflicting IDs rejected. Transfers are limited to 20,000 sessions and 16 MiB on import. Import commits in batches of 20, so earlier valid batches survive a later error. Reimporting after deletion may restore deleted observations. Detailed wait markers remain on the source.

## 0.2 adapters

Reviewed [Codex lifecycle hooks](https://developers.openai.com/codex/hooks/) and [Claude Code lifecycle hooks](https://code.claude.com/docs/en/hooks). Use `daytrace integrations doctor` to inspect PATH detection, recognized groups in the default JSON files, capabilities, service and last event timestamps. This cannot verify vendor trust, alternative profiles or actual delivery.

With editors and agents closed, back up settings, then use `daytrace integrations setup codex` or `daytrace integrations setup claude`. Review and approve the commands in the provider. Remove with `daytrace integrations remove codex` or `daytrace integrations remove claude`. The editor merges exact command groups in the default files above, reformats JSON, and removes matching groups only. An identical manually configured group also matches. Other hooks and keys are retained. No TOML changes. The installed daytrace must be on a trusted PATH.

Inside the wrapper, session start/end, submit/stop, interruption and tool boundaries are point markers. Claude failure hooks are additional points. Tool hooks can overlap or be skipped. Without inspecting payloads they cannot be matched reliably. Custom serialized adapters can use executing/finished and waiting/continued pairs. Unpaired or conflicting spans remain unclassified. Unknown is lifetime less these measured pairs. No time is classified by a missing prompt. On transient IPC failure the wrapper retries on its next beat. Stale or restarted sessions stay interrupted at their last checkpoint. Local tests cover synthetic settings and children only.

## Registered sources

Schema 4 records aliases, SSH config nicknames, UUID, health and last successful import (epoch ms). Use `daytrace devices add oracle --ssh-host oracle-vps`, `daytrace devices list` and `daytrace devices remove oracle`. Removal keeps history. On the source create a new `daytrace sessions export "$HOME/daytrace-sessions.json"` after moving any previous export aside. On the destination run `daytrace sync oracle`. This retrieves only that staged file via OpenSSH SFTP using existing configuration and a verified known host. No remote command, password storage, automatic scheduling or open port. Refresh the export explicitly before the next pull.

Alternatively import a local file with `daytrace sessions import FILE --device oracle`. The first nonempty single-device batch pins its claimed UUID. Verify that against the source status independently. A nickname does not authenticate metadata. Interrupted downloads are discarded. Processing is transactional per batch. Retry the same file after failure. Health reflects completed imports, not remote uptime. Conflicts after retention trimming or corrections need manual review. The fake SFTP test covers argument handling and identity changes. Real OpenSSH transfer remains a separate gate.
