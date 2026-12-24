FROM golang:1.25-alpine@sha256:1ae0735f00daffa3aaf1363a5184c0d2dc55c78e3db4ec70241cdac97bf84b59 AS builder
WORKDIR /src
COPY source.tar.gz /tmp/
RUN tar -xzf /tmp/source.tar.gz --strip-components=1
ENV CGO_ENABLED=0 GOMAXPROCS=2 GOMEMLIMIT=1250MiB
RUN --mount=type=cache,target=/go/pkg/mod --mount=type=cache,target=/root/.cache/go-build \
    go build -mod=readonly -trimpath -ldflags="-s -w" -o /minio .
FROM busybox:1.37.0@sha256:5b0da975d434fb4475a57a353c505122dffbe8b066b7414a3a4391e20bc41028
COPY --from=builder /minio /usr/bin/minio
COPY --from=builder /src/LICENSE /licenses/minio
RUN mkdir /data && chown 10001:10001 /data
USER 10001:10001
ENV HOME=/tmp
ENTRYPOINT ["minio","server","/data","--address",":9000","--console-address",":9001"]
