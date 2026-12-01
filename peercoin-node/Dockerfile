# Peercoin Core Node (offizielles Release-Binary, MIT).
# URL und SHA256 sind PFLICHT-Build-Argumente und haben absichtlich keine Standardwerte:
# die Dateinamen enthalten einen Build-Hash, der pro Release anders ist. Werte siehe
# peercoin-node/versions.env.example. Der Build bricht bei falscher Pruefsumme ab.
FROM debian:bookworm-slim

ARG TARGETARCH
ARG PEERCOIN_URL_AMD64
ARG PEERCOIN_URL_ARM64
ARG PEERCOIN_SHA256_AMD64
ARG PEERCOIN_SHA256_ARM64

RUN set -eux; \
    apt-get update; \
    apt-get install -y --no-install-recommends ca-certificates curl tini openssl; \
    case "${TARGETARCH}" in \
      amd64) url="${PEERCOIN_URL_AMD64}"; sum="${PEERCOIN_SHA256_AMD64}" ;; \
      arm64) url="${PEERCOIN_URL_ARM64}"; sum="${PEERCOIN_SHA256_ARM64}" ;; \
      *) echo "Unsupported TARGETARCH=${TARGETARCH}" >&2; exit 1 ;; \
    esac; \
    test -n "${url}" && test -n "${sum}"; \
    curl -fsSL "${url}" -o /tmp/peercoin.tgz; \
    echo "${sum}  /tmp/peercoin.tgz" | sha256sum -c -; \
    mkdir -p /opt/peercoin; \
    tar -xzf /tmp/peercoin.tgz -C /opt/peercoin; \
    rm -f /tmp/peercoin.tgz; \
    for b in peercoind peercoin-cli; do \
      p="$(find /opt/peercoin -type f -name "$b" | head -n 1)"; \
      test -n "$p"; \
      ln -sf "$p" "/usr/local/bin/$b"; \
    done; \
    apt-get purge -y curl; apt-get autoremove -y; \
    rm -rf /var/lib/apt/lists/*

# Gleiche UID/GID in allen Containern, damit /secrets (0600) gemeinsam lesbar ist.
RUN groupadd -g 1500 ppc && useradd -u 1500 -g 1500 -m ppc \
    && mkdir -p /data /secrets && chown 1500:1500 /data /secrets

COPY --chmod=0755 entrypoint.sh /usr/local/bin/entrypoint.sh
COPY --chmod=0755 healthcheck.sh /usr/local/bin/healthcheck.sh

USER ppc
VOLUME ["/data", "/secrets"]
# P2P 9901 (Mainnet). RPC 9902 wird NIE veroeffentlicht.
EXPOSE 9901
HEALTHCHECK --interval=60s --timeout=20s --start-period=600s --retries=5 CMD ["/usr/local/bin/healthcheck.sh"]
ENTRYPOINT ["/usr/bin/tini", "--", "/usr/local/bin/entrypoint.sh"]
