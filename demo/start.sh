#!/bin/sh
set -eu
mkdir -p /www/cgi-bin
echo AegisCloud > /www/index.html
cat > /www/cgi-bin/request <<'SCRIPT'
#!/bin/sh
case "$QUERY_STRING" in
  ''|*[!a-zA-Z0-9_-]*) marker=unmarked ;;
  *) marker=$(printf '%.64s' "$QUERY_STRING") ;;
esac
echo "event=demo_request marker=$marker" > /proc/1/fd/2
printf 'Content-Type: text/plain\r\n\r\nAegisCloud\n'
SCRIPT
chmod 755 /www/cgi-bin/request
exec httpd -f -p 8080 -h /www
