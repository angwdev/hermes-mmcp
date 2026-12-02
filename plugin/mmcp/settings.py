"""Settings for the mmcp plugin: environment variables first, then the plugin's config entry.

Every value has a default so the plugin works with no configuration at all once an
``mcp_servers.<name>`` entry exists (the image's boot step writes one from MMCP_URL).
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, Optional
from urllib.parse import urlsplit

_TRUE = {"1", "true", "yes", "on"}
_VAR = re.compile(r"\$\{(?:env:)?([A-Za-z_][A-Za-z0-9_]*)\}")


def _bool(value: Any, default: bool) -> bool:
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in _TRUE


def _num(value: Any, default: float, lo: float, hi: float) -> float:
    try:
        n = float(value)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, n))


@dataclass(frozen=True)
class Settings:
    server: str = "mmcp"
    watchdog: bool = True
    interval: float = 10.0
    grace: float = 20.0
    max_attempts: int = 6

    @classmethod
    def load(cls, plugin_cfg: Optional[Mapping[str, Any]] = None, env: Optional[Mapping[str, str]] = None) -> "Settings":
        env = os.environ if env is None else env
        cfg = dict(plugin_cfg or {})

        def pick(env_name: str, key: str) -> Any:
            v = env.get(env_name)
            return v if v not in (None, "") else cfg.get(key)

        server = str(pick("MMCP_SERVER_NAME", "server") or "mmcp").strip() or "mmcp"
        return cls(
            server=server,
            watchdog=_bool(pick("MMCP_WATCHDOG", "watchdog"), True),
            interval=_num(pick("MMCP_WATCHDOG_INTERVAL", "interval"), 10.0, 2.0, 300.0),
            grace=_num(pick("MMCP_RECONNECT_GRACE", "grace"), 20.0, 0.0, 600.0),
            max_attempts=int(_num(pick("MMCP_RECONNECT_MAX_ATTEMPTS", "max_attempts"), 6, 1, 100)),
        )


def hermes_home() -> Path:
    try:
        from hermes_constants import get_hermes_home
        return Path(get_hermes_home())
    except Exception:
        return Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")


def state_dir() -> Path:
    d = hermes_home() / "mmcp"
    d.mkdir(parents=True, exist_ok=True)
    return d


def load_raw_config() -> dict:
    """The on-disk config.yaml as a dict ({} when unreadable). Read-only."""
    try:
        from hermes_cli.config import read_raw_config
        return dict(read_raw_config() or {})
    except Exception:
        pass
    try:
        from hermes_cli.config import load_config
        return dict(load_config() or {})
    except Exception:
        return {}


def server_entry(name: str, config: Optional[Mapping[str, Any]] = None) -> dict:
    cfg = load_raw_config() if config is None else config
    entry = (cfg.get("mcp_servers") or {}).get(name)
    return dict(entry) if isinstance(entry, Mapping) else {}


def endpoint(url: str) -> Optional[tuple[str, int]]:
    """(host, port) of an http(s) URL, or None."""
    try:
        parts = urlsplit(url)
    except ValueError:
        return None
    if parts.scheme not in ("http", "https") or not parts.hostname:
        return None
    port = parts.port or (443 if parts.scheme == "https" else 80)
    return parts.hostname, port


def env_value(name: str) -> Optional[str]:
    """A variable from the process environment or Hermes's .env (never logged)."""
    v = os.environ.get(name)
    if v:
        return v
    try:
        from hermes_cli.config import get_env_value
        return get_env_value(name) or None
    except Exception:
        return None


def resolve_headers(headers: Mapping[str, Any]) -> tuple[dict, list[str]]:
    """Expand ${VAR} in header values; returns (headers, names of variables that are unset)."""
    out, missing = {}, []
    for k, v in (headers or {}).items():
        text = str(v)

        def sub(m: re.Match) -> str:
            val = env_value(m.group(1))
            if val is None:
                missing.append(m.group(1))
                return ""
            return val

        out[str(k)] = _VAR.sub(sub, text)
    return out, missing
