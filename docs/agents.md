# Agent observations

Start the service and opt in with `daytrace resume`. Run any executable explicitly.

```
daytrace run --agent codex --project resourcepilot -- codex
daytrace run --agent claude --project daytrace -- claude
daytrace run --agent build -- sh -c 'sleep 5'
```

The wrapper requires tracking at launch. A pause, loss of service or 30-second gap can interrupt measurement without terminating the child. Rewrap to start a fresh session. IDs are random UUIDs, separate from vendor session IDs. Terminal descriptors are inherited, direct child reaped, signals forwarded and negative signal codes mapped to 128+signal for the shell. A detached descendant is outside the measurement. Duration includes startup and all waiting. No inference or billing data is available.

## Optional adapters

[Codex hooks](https://developers.openai.com/codex/hooks) in ~/.codex/hooks.json and [Claude Code hooks](https://code.claude.com/docs/en/hooks) in ~/.claude/settings.json support these commands. Merge the following only if desired. Review and approve hooks following provider guidance. Do not replace existing settings.

```json
{"hooks":{
  "UserPromptSubmit":[{"hooks":[{"type":"command","command":"daytrace mark submitted </dev/null"}]}],
  "Stop":[{"hooks":[{"type":"command","command":"daytrace mark stopped </dev/null"}]}]
}}
```

Markers read only DAYTRACE_SESSION from the wrapper. No stdin, file parsing, responses, arguments or environment dumps. Submission and stop are point observations, never treated as proof of waiting. For a custom agent explicitly call `daytrace mark waiting` and `daytrace mark continued` at actual wait boundaries. Only paired markers count. Protocol v1 op agent takes id, state, and only for start, agent and nullable project, or for end, integer code. Send beat every 10 seconds. Test hooks with synthetic commands before enabling. No provider account was used to test delivery.

Use `--directory` instead of `--project NAME` to explicitly allow the service to match the current directory against the longest saved project path prefix on component boundaries. Only the resolved project and attribution source are saved on the session. Unmatched directories remain unassigned.
