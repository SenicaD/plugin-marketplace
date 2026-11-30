# `.claude/start.toml` reference (version 1)

TOML (stdlib `tomllib`, no dependencies). Keep **secrets out**: reference them by env var name.

```toml
version = 1
default_profile = "local"

[env]                       # optional; applied to every command (non-secret). ${VAR} expands from env/.start/secrets.env
UV_NO_CONFIG = "1"

[profiles.local]            # service = "local" | "remote" | "none"
db = "local"
api = "local"
[profiles.dev]
db = "remote"
api = "local"

[[preflight]]               # checked before anything starts; skipped when not needed_by an active source
id = "docker"
kind = "cmd_ok"             # command | cmd_ok | node_major | python_min | file_has | env_set
target = "docker info"      # command name / shell command / major / version / env var name
needed_by = ["db.local"]    # "svc.source" or "svc"; omit = always
hint = "shown on failure"
# file_has uses `path` + `contains` (a key/substring; the file's content is never printed)

[services.NAME]
depends_on = ["other"]      # start order and env wiring (provides_env of deps goes to this service)

[services.NAME.local]
cwd = "api"                 # relative to the project root
start = "uv run uvicorn ..."
mode = "daemon"             # daemon (default): detached, pid + log in .start/. command: start exits by itself
stop = "..."                # required for mode=command
reset = "..."               # optional destructive reset, local only
port = 8000
url = "http://localhost:8000"        # for the summary; default localhost:PORT
health = { type = "http", url = "http://localhost:8000/health" }   # or { type="tcp", port=5432 } / { type="cmd", cmd="..." }
health_timeout = 60
env = { KEY = "value" }              # extra env for this service's commands
provides_env = { K = "{url}" }       # given to services that depend on this one ({url} {host} {port}, ${VAR})

  [[services.NAME.local.setup]]      # run in order before start, local only
  name = "migrate"
  cmd = "..."
  skip_if_exists = ".venv"           # skip when this path (relative to cwd) exists
  writes_to = ["db"]                 # skipped when any listed service is remote (unless --allow-remote-writes --yes)
  sensitive = true                   # output kept in a 0600 log, never printed
  timeout = 600

[services.NAME.remote]               # never runs commands (no start/stop/setup/reset)
url = "https://dev.example.com"      # non-secret address ...
url_env = "MY_DEV_DB_URL"            # ... or the env var holding a secret URL (not stored here)
guard_contains = "dev"               # optional: refuse unless host or db name contains this (rejects bare IPs)
guard_deny = ["prod"]                # optional: refuse if host or db name contains any of these (accepts bare IPs)
health_path = "/health"              # http reachability; default: TCP connect to host:port
provides_env = { DATABASE_URL = "${MY_DEV_DB_URL}", NUXT_DEV_API_TARGET = "{url}/api" }
```

Run state lives in `.start/` (self-ignoring): `state.json`, `logs/`, optional `secrets.env`
(`KEY=VALUE`; process env wins).
