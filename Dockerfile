# Venna: docker build -t venna .        (runs the tests first: docker build --target test .)
# Conventions follow homelab-services-blood: pinned Blood toolchain, generic CPU build, uid 568.

FROM debian:trixie-slim AS build
ARG BLOOD_VERSION=0.0.24
ARG BLOOD_SHA256=e17a873659d8efbc8b772a50fdfda5d4caa34918f03d69b7bbc519028aceda94
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates clang curl git lld \
 && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL -o /tmp/blood.tar.gz \
      "https://github.com/anomalyco/blood/releases/download/v${BLOOD_VERSION}/blood-${BLOOD_VERSION}-linux-x86_64.tar.gz" \
 && echo "${BLOOD_SHA256}  /tmp/blood.tar.gz" | sha256sum -c - \
 && mkdir /opt/blood && tar -xzf /tmp/blood.tar.gz -C /opt/blood && rm /tmp/blood.tar.gz
ENV PATH=/opt/blood:$PATH
WORKDIR /src
COPY package.blood package.lock ./
RUN blood pkg fetch
COPY *.blood ./
# BLOOD_CPU=generic: without it the program needs a CPU with AVX2.
RUN mkdir build && BLOOD_CPU=generic blood build venna.main -o build/venna

FROM build AS test
# Start from an empty workspace store: Blood 0.0.24 may move the build step's store aside, and Docker
# cannot rename a folder from an earlier layer ("cannot inspect ... errno 18").
RUN rm -rf /root/.cache/blood/v1/ws && blood check && blood test

# Debian slim rather than distroless only for /bin/sh (the entrypoint sets umask).
FROM debian:trixie-slim AS venna
RUN apt-get update \
 && apt-get upgrade -y --no-install-recommends \
 && apt-get install -y --no-install-recommends ca-certificates tzdata \
 && rm -rf /var/lib/apt/lists/* \
 && groupadd --system --gid 568 apps \
 && useradd --system --uid 568 --gid 568 --no-create-home apps \
 && install -d -o apps -g apps /data
COPY --from=build /src/build/venna /usr/local/bin/venna
ENV DATA_DIR=/data PORT=8080
USER 568:568
VOLUME /data
EXPOSE 8080
HEALTHCHECK --interval=60s --timeout=5s --start-period=20s CMD ["venna", "--health"]
# umask 077: the database and its WAL file are readable by this user only.
ENTRYPOINT ["/bin/sh", "-c", "umask 077 && exec venna \"$@\"", "venna"]
CMD ["serve"]
