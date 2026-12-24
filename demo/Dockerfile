FROM busybox:1.37.0@sha256:5b0da975d434fb4475a57a353c505122dffbe8b066b7414a3a4391e20bc41028
COPY start.sh /opt/demo/start.sh
USER 10001:10001
EXPOSE 8080
ENTRYPOINT ["sh", "/opt/demo/start.sh"]
