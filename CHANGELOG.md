# Changelog

## 0.1.0 (2026-12-02)

First release, built on `nousresearch/hermes-agent:v0.23.6` (pinned by digest).

- The `mmcp` Hermes plugin, in the image's read-only plugin tree: a reconnect watchdog, the tools
  `mmcp_status` and `mmcp_reconnect` (toolset `mmcp_kit`), the skills `mmcp:mmcp-operator` and
  `mmcp:mmcp-builder`, and `hermes mmcp status|test|connect|reconnect` (`connect` checks a token before
  saving it and applies it without a restart).
- The watchdog spots MMCP going down and coming back with a TCP probe that sends no token and sees
  through Docker's port proxy. It reconnects after a grace period, checks that every module's tools
  arrived, and never retries auth or config errors.
- Boot step `03-mmcp-bootstrap` applies `MMCP_URL`, `MMCP_SERVER_NAME`, `MMCP_TOOL_TIMEOUT`,
  `HERMES_API_TOOLSETS` and `HERMES_MMCP_PLUGIN` to config.yaml on every start. config.yaml refers to
  `${MMCP_TOKEN}` and never holds the token. The step writes only when something changed and never
  fails the boot.
- API server on by default (port 8642), Docker health check, OCI labels, multi-arch CI build to GHCR.
