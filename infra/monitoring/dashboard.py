def dashboard():
    panels = []
    for i, (title, query, unit) in enumerate([
        ("Demo requests observed by Alloy", "sum(aegis_demo_requests_total)", "short"),
        ("Scrape targets up", "sum(up)", "short"),
        ("Demo CPU • cores", 'sum(rate(container_cpu_usage_seconds_total{namespace="aegis-lab",container="web"}[2m]))', "short"),
        ("Demo working memory", 'sum(container_memory_working_set_bytes{namespace="aegis-lab",container="web"})', "bytes"),
        ("Lab network received", 'sum(rate(container_network_receive_bytes_total{namespace="aegis-lab"}[2m]))', "Bps"),
        ("Lab network sent", 'sum(rate(container_network_transmit_bytes_total{namespace="aegis-lab"}[2m]))', "Bps"),
        ("Demo request logs", '{job="demo"} |= "event=demo_request"', ""),
    ]):
        logs = not unit
        source = "loki" if logs else "prometheus"
        panels.append(dict(id=i+1, title=title, type="logs" if logs else "timeseries",
                           datasource=dict(type=source, uid=source),
                           targets=[dict(expr=query, refId="A")],
                           fieldConfig=dict(defaults=dict(unit=unit), overrides=[]),
                           gridPos=dict(x=i%2*12, y=i//2*8, w=24 if logs else 12, h=8)))
    return dict(uid="aegis", title="AegisCloud • Local infrastructure", schemaVersion=39,
                refresh="15s", time={"from": "now-15m", "to": "now"}, panels=panels)
