import asyncio
import fcntl
import json
import os
import signal
import stat
from datetime import date

from .agents import handle, poll
from .analytics import bounds, report
from .core import Error, Paths, log, private, private_file, unique
from .ipc import LIMIT, MAX_REPLY, peer
from .preferences import category, configure, rule
from .privacy import delete, history
from .projects import assign, assign_agent, project
from .storage import Store, mono, now, require, slept
from .transfer import portable, receive


class Service:
    def __init__(self, s: Store):
        self.s = s
        self.seen = -100000
        self.clients = 0
        self.next_prune = 0

    def dispatch(self, d: dict):
        require(type(d.get("v")) is int and d.pop("v") == 1)
        op = d.pop("op", None)
        s = self.s
        if op == "database":
            from .admin import administer

            return administer(s, **d)
        if op == "goals":
            from .goals import goals

            return goals(s, **d)
        if op == "alerts":
            from .goals import progress

            require(not d)
            return sum(r["alert"] for r in progress(s, date.today(), True))
        if op == "devices":
            from .devices import devices

            return devices(s, **d)
        if op == "indicator":
            require(not d)
            a, b = bounds(str(date.today()), str(date.today()))
            return dict(
                enabled=s.settings()["enabled"],
                desktop=s.settings()["desktop"],
                active=s.scalar(
                    "SELECT coalesce(sum(min(end,?)-max(start,?)),0) FROM activity WHERE start<? AND end>? AND state='active'",
                    b,
                    a,
                    b,
                    a,
                ),
                running=s.scalar(
                    "SELECT count(*) FROM sessions WHERE status='running' AND end>=?", now() - 30000
                ),
            )
        if op == "integrations":
            require(not d)
            return dict(
                service="running",
                enabled=s.settings()["agents"] and s.settings()["enabled"],
                last_event=s.scalar("SELECT max(at) FROM events"),
                last_by_agent=s.rows(
                    "SELECT agent,max(at) AS at FROM events JOIN sessions ON session=id WHERE origin='local' GROUP BY agent LIMIT 100"
                ),
            )
        if op == "report":
            require(set(d) == {"first", "last"})
            return report(s, **d) | {
                "collector": "connected" if mono() - self.seen < 30000 else "offline"
            }
        if op == "delete":
            return delete(s, **d)
        if op == "history":
            return history(s, **d)
        if op == "portable":
            return portable(s, **d)
        if op == "receive":
            return receive(s, **d)
        if op == "configure":
            self.next_prune = 0
            return configure(s, **d)
        if op == "rule":
            return rule(s, **d)
        if op == "category":
            return category(s, **d)
        if op == "project":
            return project(s, **d)
        if op == "assign_agent":
            return assign_agent(s, **d)
        if op == "assign":
            return assign(s, **d)
        if op == "agent":
            return handle(s, d, now())
        if op in ("status", "doctor", "pause", "resume"):
            require(not d)
            if op in ("pause", "resume"):
                s.disconnect()
                at, tick = now(), mono()
                if op == "pause" and s.settings()["enabled"]:
                    s.paused = (at, tick)
                if op == "resume":
                    s.checkpoint_pause(at, tick)
                s.tick = tick
                s.set("enabled", op == "resume")
                if op == "pause":
                    s.db.execute("UPDATE sessions SET status='interrupted' WHERE status='running'")
            result = {
                "service": "running",
                "collector": "connected" if mono() - self.seen < 30000 else "offline",
                "settings": s.settings(),
            }
            if op == "doctor":
                result["database"] = "ok" if s.scalar("PRAGMA quick_check(1)") == "ok" else "failed"
            return result
        if op == "observe":
            reset = d.pop("reset", False)
            idle = d.pop("idle", 0)
            require(type(reset) is bool)
            require(set(d) == {"state", "app", "title", "tick"})
            tick = d["tick"]
            require(
                type(tick) is int and 0 <= mono() - tick <= 5000 and isinstance(d["state"], str)
            )
            if tick > s.tick:
                s.wake(now(), tick, slept())
            if reset and tick > s.tick:
                s.disconnect()
            s.observe(d["state"], d["app"], d["title"], now(), tick, idle)
            self.seen = mono()
            cfg = s.settings()
            return {
                "enabled": cfg["enabled"] and cfg["desktop"],
                "titles": cfg["titles"],
                "timeout": cfg["timeout"],
                "excluded": [a[0] for a in s.db.execute("SELECT app FROM apps WHERE excluded=1")],
            }
        raise Error("Unknown operation")

    async def client(self, r, w):
        if self.clients >= 32 or not peer(w.get_extra_info("socket")):
            w.close()
            return
        self.clients += 1
        try:
            async with asyncio.timeout(5):
                try:
                    raw = await r.readuntil(b"\n")
                    d = json.loads(raw.decode(), object_pairs_hook=unique)
                    require(isinstance(d, dict) and isinstance(d.get("op"), str))
                    with self.s.transaction():
                        deleting = d.get("op") == "delete"
                        data = self.dispatch(d)
                        out = json.dumps({"data": data}).encode() + b"\n"
                        if len(out) > MAX_REPLY:
                            raise Error("Result too large. Select a shorter period.")
                    if deleting:
                        self.s.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
                except Error as e:
                    out = json.dumps({"error": str(e)}).encode() + b"\n"
                except (
                    ValueError,
                    TypeError,
                    KeyError,
                    RecursionError,
                    OverflowError,
                    asyncio.LimitOverrunError,
                ):
                    out = b'{"error":"Invalid message"}\n'
                except Exception as e:
                    log("request_failed", e)
                    out = b'{"error":"Storage operation failed"}\n'
                w.write(out)
                await w.drain()
        except (TimeoutError, OSError, asyncio.IncompleteReadError):
            pass  # peer left
        finally:
            w.close()
            self.clients -= 1

    def maintain(self):
        cfg = self.s.settings()
        if cfg["automatic_backups"] and now() - cfg.get("last_backup", 0) >= 86400000:
            from .admin import backup

            try:
                backup(self.s, "daily")
                with self.s.db:
                    self.s.set("last_backup", now())
            except Exception as exc:
                log("backup_failed", exc)
        with self.s.transaction():
            poll(self.s, now())
            self.s.db.execute(
                "UPDATE sessions SET status='interrupted' WHERE status='running' AND end<?",
                (now() - 30000,),
            )
            if self.s.beats:
                self.s.beats = {
                    r[0]: self.s.beats[r[0]]
                    for r in self.s.db.execute("SELECT id FROM sessions WHERE status='running'")
                    if r[0] in self.s.beats
                }
            days = self.s.settings()["retention"]
            if days and mono() >= self.next_prune:
                self.next_prune = mono() + 3600000
                self.s.prune(now() - days * 86400000)


async def serve():
    os.umask(0o077)
    p = Paths.current()
    private(p.socket.parent)
    private(p.db.parent)
    private_file(p.db.parent / "service.lock")
    private_file(p.socket.parent / "lock")
    with (
        (p.db.parent / "service.lock").open("a") as lock,
        (p.socket.parent / "lock").open("a") as runtime_lock,
    ):
        fcntl.flock(runtime_lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        if p.socket.exists():
            require(stat.S_ISSOCK(p.socket.lstat().st_mode))
            p.socket.unlink()
        s = Store(p.db)
        api = Service(s)
        stop = asyncio.Event()
        for sig in (signal.SIGTERM, signal.SIGINT):
            asyncio.get_running_loop().add_signal_handler(sig, stop.set)
        async with await asyncio.start_unix_server(
            api.client, str(p.socket), limit=LIMIT, backlog=32
        ) as server:
            p.socket.chmod(0o600)
            while not stop.is_set():
                api.maintain()
                try:
                    await asyncio.wait_for(stop.wait(), 10 if s.attached else 30)
                except TimeoutError:
                    continue
            server.close()
            p.socket.unlink(missing_ok=True)
            with s.db:
                s.disconnect()
                s.checkpoint_pause(now(), mono())
                s.db.execute("UPDATE sessions SET status='interrupted' WHERE status='running'")
            s.db.close()


if __name__ == "__main__":
    try:
        asyncio.run(serve())
    except Exception as e:
        log("service_failed", e)
        raise SystemExit(1) from None
