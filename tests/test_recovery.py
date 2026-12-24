import json

from backend import recovery


def deployment(generation, template, failed=False):
    return dict(metadata=dict(uid="demo", generation=generation,
                              resourceVersion=str(generation),
                              annotations={"deployment.kubernetes.io/revision": str(generation)}),
                spec=dict(template=template, replicas=1),
                status=dict(observedGeneration=generation, availableReplicas=1,
                            updatedReplicas=int(not failed), replicas=1,
                            conditions=[dict(type="Progressing", status="False",
                                             reason="ProgressDeadlineExceeded")] if failed else []))


def test_old_generation_is_ignored():
    stale = deployment(2, {}, True)
    stale["status"]["observedGeneration"] = 1
    assert not recovery.expired(stale)
    assert not recovery.complete(stale)


def test_only_rollback_verified_revision_once(monkeypatch):
    observer = recovery.Observer()
    good = deployment(1, {"image": "good"})
    bad = deployment(2, {"image": "broken"}, True)
    patches, events = [], []
    current = bad

    def lab(*args):
        if args[0] == "get":
            return json.dumps(current)
        patches.append(json.loads(args[-1]))

    monkeypatch.setattr(recovery, "lab", lab)
    monkeypatch.setattr(recovery, "http_ok", lambda: True)
    monkeypatch.setattr(recovery, "emit", lambda kind, **kwargs: events.append(kind))
    observer.tick()
    assert not patches
    current = good
    observer.tick()
    current = bad
    observer.tick()
    observer.tick()
    assert patches == [[dict(op="test", path="/metadata/resourceVersion", value="2"),
                        dict(op="replace", path="/spec/template", value={"image": "good"})]]
    current = good
    observer.tick()
    assert events[-1] == "recovered"


def test_failed_http_does_not_establish_baseline(monkeypatch):
    observer = recovery.Observer()
    monkeypatch.setattr(recovery, "lab", lambda *args: json.dumps(deployment(1, {"image": "a"})))
    monkeypatch.setattr(recovery, "http_ok", lambda: False)
    monkeypatch.setattr(recovery, "emit", lambda *args, **kwargs: None)
    observer.tick()
    assert observer.good is None
