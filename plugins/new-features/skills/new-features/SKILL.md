---
name: new-features
description: Summarize what is new in Claude Code from the official changelog for the last N days (default 30). Use when the user types /new-features [days] or asks what's new, what changed or which features shipped recently in Claude Code.
---

# new-features

Gives the user a short digest of recent Claude Code changes, built from the official
changelog (`anthropics/claude-code` `CHANGELOG.md`). Never answer from memory: the
changelog moves weekly.

Argument: optional number of days (`/new-features 14`). Default 30.

## Steps

1. Run the helper. It fetches the changelog, adds release dates from the GitHub releases
   API (the changelog itself has no dates), and writes the matching versions to a file:

   ```
   python3 "${CLAUDE_PLUGIN_ROOT}/bin/changelog.py" <days> "$TMPDIR/claude-code-changelog.md"
   ```

   If `TMPDIR` is unset, use `/tmp/claude-code-changelog.md`, or the scratchpad directory
   when the session names one. Stdout is only an index: source URL, window, one line per
   version (version, date, item count) and the file path.

2. The file is large (about 20 KB per version, hundreds of KB for 30 days). Do not read it
   whole into the main context. Either:
   - delegate to one subagent on a cheap model (haiku or sonnet): give it the file path,
     the grouping below and the length limit, and ask for the finished digest; or
   - for 7 days or fewer, read the file in chunks yourself.

3. Write the digest. Group by theme and skip minor bug fixes:
   - Models and defaults
   - New commands and skills
   - Tools and agents
   - MCP and hooks
   - Permissions and safety
   - IDE (VS Code, Desktop)
   - Performance
   - Behavior changes or deprecations the user must act on (include any dated ones)

   Keep it to about 25 lines. Name the version for notable items (`2.1.331`). Open with the
   window and the version range, for example "2.1.316 to 2.1.332, 2026-10-31 to 2026-11-25".

## Rules

- If the helper prints "release dates unavailable" (offline or API rate limit), say that
  versions are undated and the window is approximate.
- If the fetch fails, say so. Do not fall back to memory.
- Offer to dig into one version or theme; do not dump the raw changelog.
