from daytrace.timeline import lanes, viewport


def test_viewport():
    data = dict(
        start=0,
        end=100,
        measured_until=80,
        human=[
            dict(start=10, end=11, state="active", app="a"),
            dict(start=20, end=30, state="idle", app=None),
        ],
        sessions=[],
    )
    assert len(viewport(data, 1, 0, {"app": "a"})["human"]) == 1
    gaps = viewport(data, 2, 0, {"state": "unknown"})["human"]
    assert [(x["start"], x["end"]) for x in gaps] == [(0, 10), (11, 20), (30, 80)]
    assert not viewport(data, 2, 1, {"state": "idle"})["human"]
    assert len(lanes([dict(start=i, end=i + 5) for i in range(10000)])) == 5
