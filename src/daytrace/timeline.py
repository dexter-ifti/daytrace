"""Pure viewport calculations. Create gaps before applying filters."""

import heapq


def lanes(sessions):
    tracks: list[list] = []
    free: list[tuple[int, int]] = []
    for r in sessions:
        if free and free[0][0] <= r["start"]:
            _, idx = heapq.heappop(free)
        else:
            idx = len(tracks)
            tracks.append([])
        tracks[idx].append(r)
        heapq.heappush(free, (r["end"], idx))
    return tracks


def gaps(data):
    cursor = data.get("measured_from", data["start"])
    for r in data["human"]:
        if cursor < r["start"]:
            yield dict(
                start=cursor, end=r["start"], state="unknown", app=None, category=None, project=None
            )
        yield r
        cursor = r["end"]
    if not data.get("dense") and cursor < data["measured_until"]:
        yield dict(
            start=cursor,
            end=data["measured_until"],
            state="unknown",
            app=None,
            category=None,
            project=None,
        )


def viewport(data, zoom, index, filters):
    size = (data["end"] - data["start"] + zoom - 1) // zoom
    a = data["start"] + size * index
    b = min(data["end"], a + size)

    def match(row):
        return (
            row["start"] < b
            and (row["end"] > a or a == row["start"])
            and all(row.get(k, "agents" if k == "state" else None) == v for k, v in filters.items())
        )

    return data | dict(
        view=(a, b),
        human=list(filter(match, gaps(data))),
        sessions=list(filter(match, data["sessions"])),
    )
