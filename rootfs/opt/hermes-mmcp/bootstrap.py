"""hermes-mmcp boot step: bring config.yaml in line with the container's MMCP_* environment.

Runs on every container start as the hermes user (cont-init.d/03-mmcp-bootstrap), after the
stock Hermes setup has seeded $HERMES_HOME. It only writes when something differs, never touches
secrets (the token stays in the environment or .env and is referenced as ${MMCP_TOKEN}), and
never fails the boot: problems are printed and the container starts anyway.

Environment:
  MMCP_URL               MMCP endpoint, e.g. http://minecraft:8765/mcp. Sets mcp_servers.<name>.url.
  MMCP_TOKEN             Bearer token (or put it in $HERMES_HOME/.env). Referenced, never copied.
  MMCP_SERVER_NAME       Name of the mcp_servers entry (default mmcp).
  MMCP_TOOL_TIMEOUT      Seconds per MMCP tool call (mcp_servers.<name>.timeout); unset = Hermes default.
  HERMES_MMCP_PLUGIN     true (default) = enable the mmcp plugin unless it is in plugins.disabled.
  HERMES_API_TOOLSETS    Comma list for platform_toolsets.api_server, e.g. "mmcp,mmcp_kit,skills".
                         Unset = leave as is. "default" = remove the override (Hermes default set).
"""

from __future__ import annotations

import os
import sys

TRUE = {"1", "true", "yes", "on"}


def log(msg: str) -> None:
    print(f"[hermes-mmcp] {msg}", flush=True)


def token_in_dotenv(env: dict) -> bool:
    """Whether $HERMES_HOME/.env has a non-empty MMCP_TOKEN line (the value is not kept)."""
    home = env.get("HERMES_HOME") or "/opt/data"
    try:
        with open(os.path.join(home, ".env"), encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line.startswith("export "):
                    line = line[7:].lstrip()
                if line.startswith("MMCP_TOKEN=") and line[len("MMCP_TOKEN="):].strip().strip("'\""):
                    return True
    except OSError:
        pass
    return False


def desired_changes(raw: dict, env: dict) -> tuple[dict, list[str]]:
    """Return (partial config to merge, human-readable notes). Pure: unit-tested."""
    patch: dict = {}
    notes: list[str] = []
    name = (env.get("MMCP_SERVER_NAME") or "mmcp").strip() or "mmcp"
    servers = raw.get("mcp_servers") or {}
    current = dict(servers.get(name) or {})

    url = (env.get("MMCP_URL") or "").strip()
    if url:
        entry = dict(current)
        if entry.get("url") != url:
            entry["url"] = url
            notes.append(f"mcp_servers.{name}.url -> {url}")
        headers = dict(entry.get("headers") or {})
        if not headers.get("Authorization"):
            headers["Authorization"] = "Bearer ${MMCP_TOKEN}"
            entry["headers"] = headers
            notes.append(f"mcp_servers.{name}.headers.Authorization -> Bearer ${{MMCP_TOKEN}}")
        if entry.get("enabled") is False:
            notes.append(f"mcp_servers.{name} is disabled in config.yaml; left disabled")
        timeout = (env.get("MMCP_TOOL_TIMEOUT") or "").strip()
        if timeout:
            try:
                t = int(float(timeout))
                if entry.get("timeout") != t:
                    entry["timeout"] = t
                    notes.append(f"mcp_servers.{name}.timeout -> {t}")
            except ValueError:
                notes.append(f"MMCP_TOOL_TIMEOUT={timeout!r} is not a number; ignored")
        if entry != current:
            patch["mcp_servers"] = {name: entry}
        if not env.get("MMCP_TOKEN") and not token_in_dotenv(env):
            notes.append("MMCP_TOKEN is not set in the environment; it must be in $HERMES_HOME/.env "
                         "(hermes mmcp connect writes it there)")
    elif not current:
        notes.append(f"MMCP_URL not set and no mcp_servers.{name} entry: MMCP tools are off "
                     "(set MMCP_URL + MMCP_TOKEN, or run: hermes mmcp connect)")

    plugins = dict(raw.get("plugins") or {})
    if (env.get("HERMES_MMCP_PLUGIN") or "true").strip().lower() in TRUE:
        enabled = list(plugins.get("enabled") or [])
        disabled = list(plugins.get("disabled") or [])
        if "mmcp" in disabled:
            notes.append("plugin mmcp is in plugins.disabled; left disabled")
        elif "mmcp" not in enabled:
            patch["plugins"] = {**plugins, "enabled": enabled + ["mmcp"]}
            notes.append("plugins.enabled += mmcp")

    api = env.get("HERMES_API_TOOLSETS")
    if api is not None and api.strip():
        pts = dict(raw.get("platform_toolsets") or {})
        if api.strip().lower() == "default":
            if "api_server" in pts:
                pts.pop("api_server")
                patch["platform_toolsets"] = pts
                notes.append("platform_toolsets.api_server removed (Hermes default)")
        else:
            want = [t.strip() for t in api.split(",") if t.strip()]
            if pts.get("api_server") != want:
                pts["api_server"] = want
                patch["platform_toolsets"] = pts
                notes.append(f"platform_toolsets.api_server -> {want}")
    return patch, notes


def main() -> int:
    try:
        from hermes_cli.config import read_raw_config, save_config
    except Exception as exc:
        log(f"cannot import Hermes config API ({exc}); skipping")
        return 0
    try:
        raw = dict(read_raw_config() or {})
    except Exception as exc:
        log(f"cannot read config.yaml ({exc}); skipping")
        return 0
    patch, notes = desired_changes(raw, dict(os.environ))
    for n in notes:
        log(n)
    if not patch:
        log("config up to date")
        return 0
    # platform_toolsets removal must replace the section, not merge into it.
    replace_pts = "platform_toolsets" in patch and "api_server" not in patch["platform_toolsets"]
    try:
        if replace_pts:
            full = dict(raw)
            full.update(patch)
            save_config(full)
        else:
            save_config(patch, merge_existing=True)
        log("config.yaml updated")
    except SystemExit as exc:  # managed configs call sys.exit
        log(f"config.yaml not updated (exit {exc.code})")
    except Exception as exc:
        log(f"config.yaml not updated: {type(exc).__name__}: {exc}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
