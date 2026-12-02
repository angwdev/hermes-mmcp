# syntax=docker/dockerfile:1
# hermes-mmcp: Hermes Agent with MMCP (Minecraft MCP server) built in.
#
# The base is the official Hermes Agent image, pinned by version AND multi-arch digest so a
# rebuild is reproducible; bump both together (scripts/bump-hermes.sh) and re-run the tests.
ARG HERMES_VERSION=v0.23.6
ARG HERMES_DIGEST=sha256:0baca7f8fc79c3cac0b06d3537e8d2e98b5ee1283f2d7d73a763d42cabfa579b
FROM nousresearch/hermes-agent:${HERMES_VERSION}@${HERMES_DIGEST}

ARG HERMES_VERSION
ARG HERMES_MMCP_VERSION=0.1.0
ARG VCS_REF=unknown

LABEL org.opencontainers.image.title="hermes-mmcp" \
      org.opencontainers.image.description="Hermes Agent with MMCP (Minecraft MCP server) integration built in" \
      org.opencontainers.image.source="https://github.com/angwdev/hermes-mmcp" \
      org.opencontainers.image.documentation="https://github.com/angwdev/hermes-mmcp/wiki" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="${HERMES_MMCP_VERSION}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.base.name="docker.io/nousresearch/hermes-agent:${HERMES_VERSION}" \
      net.angw.hermes-mmcp.hermes-version="${HERMES_VERSION}"

USER root

# The mmcp plugin lives in the image's (read-only, root-owned) bundled plugin tree, so an agent
# session cannot modify it. Bundled plugins still load only when enabled; the boot step enables it.
COPY --chmod=a+rX,go-w plugin/mmcp/ /opt/hermes/plugins/mmcp/
COPY --chmod=0755 rootfs/etc/cont-init.d/03-mmcp-bootstrap /etc/cont-init.d/03-mmcp-bootstrap
COPY --chmod=a+rX,go-w rootfs/opt/hermes-mmcp/ /opt/hermes-mmcp/
RUN chmod 0755 /opt/hermes-mmcp/healthcheck.sh \
    && printf '%s\n' "${HERMES_MMCP_VERSION}" > /opt/hermes-mmcp/VERSION \
    && /opt/hermes/.venv/bin/python -c "import ast,pathlib; [ast.parse(p.read_text(), str(p)) for p in pathlib.Path('/opt/hermes/plugins/mmcp').glob('*.py')]"

# Defaults for running as MMCP's LLM: the OpenAI-compatible API server on 8642.
# API_SERVER_KEY must be set (env or $HERMES_HOME/.env) before the API is reachable from outside.
ENV API_SERVER_ENABLED=true \
    API_SERVER_HOST=0.0.0.0 \
    API_SERVER_PORT=8642 \
    HERMES_MMCP_VERSION=${HERMES_MMCP_VERSION}

EXPOSE 8642
HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=3 CMD ["/opt/hermes-mmcp/healthcheck.sh"]

CMD ["gateway", "run"]
