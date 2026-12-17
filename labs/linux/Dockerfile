FROM debian:bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
      bash ca-certificates coreutils curl diffutils dnsutils file findutils \
      grep iproute2 iputils-ping less lsof procps ripgrep sed sysstat util-linux \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /lab
COPY run.sh verify.sh worker.sh /lab/
RUN chmod 755 /lab/*.sh
USER 65534:65534
CMD ["/lab/run.sh"]
