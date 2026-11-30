---
name: start
description: Start a project's stack (db, api, ui, ...) from its checked-in manifest .claude/start.toml, either all local or a dev profile that points at shared resources. Use when the user types /start, /start create, /start update, /start stop or /start status, or asks to start, run, bring up or stop the app/stack locally or against dev.
---

# start

Brings up the project's stack from a manifest in the repo (`.claude/start.toml`), starts the
processes itself, waits for them to be healthy, and reports URLs. All mechanics live in
`${CLAUDE_PLUGIN_ROOT}/bin/start` (Python, stdlib only); you route to it and handle the
parts that need judgment: the wizard, confirmations, and explaining failures.

Set `START="${CLAUDE_PLUGIN_ROOT}/bin/start"`. Run it from the project (it finds the
manifest upward from the cwd, or pass `--project DIR`). Every command takes `--json` where
useful. Exit codes: 0 ok, 1 manifest/usage error, 2 preflight failed, 3 setup/start failed.

## Concepts

- **Source per service.** Each service is `local` (this tool starts it) or `remote` (already
  running elsewhere: it is only checked for reachability and dependents are pointed at it).
- **Profile** = a source per service. `local` = everything here. `dev` = usually remote DB,
  local API and UI. Per-run overrides: `/start dev api=remote`, `/start local web=none`.
- Full manifest schema: `references/manifest.md`. A complete example (THEMIS):
  `examples/themis.start.toml` in the plugin.

## Commands

### `/start [profile] [service=source ...]`
1. No manifest? Say so and offer `/start create`. Do not guess commands.
2. `$START plan [profile] [overrides]`. Show the user the resolved plan in one short block,
   especially which services are **remote**. For `dev`/remote runs this is the moment they
   see what they are connecting to; never proceed past a failed preflight.
3. Preflight problems (exit 2): report each with its hint. Do not try to fix the environment
   (no installing Docker, no editing `~/.npmrc`, no editing global tool config).
4. `$START up [profile] [overrides]`. Report the final table (service, source, URL). Run it
   as a normal foreground command; the script backgrounds the servers itself.
5. On failure (exit 3) show the redacted log tail it printed and diagnose. Do not retry blindly.

### `/start create`  (wizard)
Goal: write `.claude/start.toml`. Never overwrite an existing manifest here; if one exists,
use `/start update` instead.

1. **Scan.** `$START scan --json`. Read the README quick-start and `AGENTS.md`/`CLAUDE.md`
   for anything the scan can't see (ports, health endpoints, one-time steps, known quirks).
2. **Ask, in rounds, only what you cannot know**, with `AskUserQuestion` (max 4 questions
   per round; give a recommended default first):
   - Round 1, shape: confirm the service list you detected (db/api/web/worker/...), and
     whether any service can also run **remote** (use the shared dev instance). If the user
     says nothing is ever remote, skip the dev questions entirely and write only `local`.
   - Round 2, per service that may be remote: the URL or host (non-secret, or
     "I'll supply it as an env var"), the **name of the env var** holding a secret URL, and
     the `guard_contains` text a safe host/database name must contain (e.g. `dev`).
   - Round 3, profiles and safety: confirm profile names/contents (`local`, `dev`, extras),
     which setup steps (migrate, seed, installs) exist, and which of them write to a
     service that may be remote (`writes_to`). Migrate/seed against remote stay off.
   - Round 4, preflight: propose checks derived from the scan (docker, node major from
     `.nvmrc`, private-registry token, `.env` files) and ask only for gaps.
   Never ask for, accept, or write a secret value. If the user pastes one, do not echo it;
   tell them to put it in an env var or `.start/secrets.env` and carry on without it.
3. **Draft** the manifest from the answers using the schema. Use `cmd_ok` (not `command`)
   for tools that can exist but be broken (docker: `docker info`). Prefer the project's own
   documented commands over invented ones. Mark anything you could not confirm with a
   `# PLACEHOLDER:` comment and list those for the user.
4. **Validate and preview.** Write it to a temp path first, or show it; run
   `$START validate` and `$START plan <each profile>` against it. Show the user the manifest
   and the resolved plan per profile, then write `.claude/start.toml` only after they confirm.
5. Tell the user: `.start/` (state, logs, secrets file) is self-ignoring; whether the
   manifest should be committed is their call (it contains no secrets); list placeholders.

### `/start update`
1. `$START drift` plus `$START validate`. Summarize drift items.
2. For each item propose a concrete manifest edit; ask before changing anything that alters
   remote targets, guards, or `writes_to`. Re-ask only the wizard questions the drift
   actually reopens (e.g. a new compose service: should it ever be remote?).
3. Apply edits with Edit, re-run `validate` and `plan`, show the diff.

### `/start status` · `/start stop [svc]` · `/start logs <svc>` · `/start reset <svc>`
- `status`: `$START status`. It distinguishes what `/start` started from what was already running.
- `stop`: `$START stop`. It only stops what `/start` started; things that were already up are left alone and it says so.
- `logs`: `$START logs <svc> -n 60` (redacted tail).
- `reset`: destroys local data (e.g. `docker compose down -v`). Refused for remote sources. Ask the user to confirm explicitly, then `$START reset <svc> --yes`.

## Hard rules

- **Remote is read-only by default.** Setup steps that declare `writes_to` a remote service
  are skipped. Only if the user explicitly asks to run them (e.g. "also run migrations
  against dev"), name the exact steps and the remote target, get a clear yes via
  `AskUserQuestion`, then pass `--allow-remote-writes --yes`. Seeding or resetting a shared
  dev database: advise against and require the same explicit yes.
- **Never print or read secrets.** Don't `cat` `.start/secrets.env`, `.start/logs/setup-*.log`
  files marked sensitive (the seed log holds a generated admin password), `.env`, or
  `~/.npmrc`. If the user needs the seeded credentials, tell them which file to open
  themselves. Don't put secret values in commands, tests or messages.
- Don't edit global tool configuration to make a preflight pass; report it.
- Never add a `prod` profile or a production URL. If asked, decline and explain the guard.
- Don't commit the manifest or `.start/` yourself unless asked.
