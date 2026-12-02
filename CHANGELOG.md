# Changelog

## 0.1.0 (unreleased)

First release. Base: `nousresearch/hermes-agent:v0.23.6` (pinned by digest).

- `mmcp` Hermes plugin, bundled in the image's read-only plugin tree:
  - reconnect watchdog in the gateway: notices MMCP coming back after a restart (token-free
    connection probe that also sees through Docker's port proxy), reconnects after a grace period,
    re-checks that every module's tools arrived; never retries auth or config errors;
  - tools `mmcp_status` and `mmcp_reconnect` (toolset `mmcp_kit`);
  - skills `mmcp:mmcp-operator` and `mmcp:mmcp-builder`;
  - CLI `hermes mmcp status|test|connect|reconnect`; `connect` validates a token before saving it
    and applies it to the running gateway without a restart.
- Boot step `03-mmcp-bootstrap`: `MMCP_URL`, `MMCP_TOKEN`, `MMCP_SERVER_NAME`, `MMCP_TOOL_TIMEOUT`,
  `HERMES_API_TOOLSETS`, `HERMES_MMCP_PLUGIN` → config.yaml, idempotent, never fails the boot.
- API server on by default (port 8642), Docker `HEALTHCHECK`, OCI labels, multi-arch CI build to GHCR.
