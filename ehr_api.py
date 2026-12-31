"""Loopback-only mock EHR. Search is current state. The local event feed retains deliveries."""
import argparse
from contextlib import contextmanager
import socket
from threading import Thread
import time

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
import uvicorn

from ehr_mapping import START, advance_digest, resources, to_record, to_resource, utc
from pipeline import SAMPLE, UPDATE


class Feed:
    """Single-process append-only scenario. Only valid newer versions enter search."""
    def __init__(self, initial=(), changes=()):
        self.events = []
        self.digests = [START]
        self.current = {}
        self.versions = set()
        self.changes = list(changes)
        self.append(initial)

    def append(self, batch):
        for resource in batch:
            self.digests.append(advance_digest(self.digests[-1], resource))
            self.events.append(resource)
            try:
                row, version = to_record(resource)
            except ValueError:
                continue
            if (row[0], version) in self.versions:
                continue
            self.versions.add((row[0], version))
            prior = self.current.get(row[0])
            if not prior or row[-1] > utc(prior["meta"]["lastUpdated"]):
                self.current[row[0]] = resource


def demo():
    changes = list(resources(UPDATE))
    for index, status, stamp in [(0, "Completed", "2026-10-12T10:00:00Z"),
                                  (3, "Cancelled", "2026-10-12T11:00:00Z")]:
        row, _ = to_record(changes[index])
        changes.append(to_resource((*row[:6], status, row[7], stamp)))
    return Feed(resources(SAMPLE), changes)


def create_app(feed):
    app = FastAPI(title="ReferralDesk · synthetic R4-inspired mock", docs_url=None, redoc_url=None)

    @app.get("/fhir/ServiceRequest/{ref}")
    async def read(ref: str):
        if ref not in feed.current:
            raise HTTPException(404, "Unknown referral")
        return JSONResponse(feed.current[ref], media_type="application/fhir+json")

    @app.get("/fhir/ServiceRequest")
    async def search(request: Request, patient: str | None = None, status: str | None = None,
                     _id: str | None = None, _lastUpdated: str | None = None,
                     _count: int = Query(50, ge=1, le=1000), offset: int = Query(0, ge=0),
                     snapshot: int | None = None):
        size = len(feed.events)
        if snapshot is not None and snapshot != size:
            raise HTTPException(409, "Source advanced. Restart search")
        if _lastUpdated is not None:
            try:
                op, since = _lastUpdated[:2], utc(_lastUpdated[2:])
                if op not in ("ge", "gt"):
                    raise ValueError
            except ValueError:
                raise HTTPException(400, "Use ge or gt followed by a zoned whole-second timestamp")
        matches = []
        for ref, r in sorted(feed.current.items()):
            if _id is not None and ref != _id:
                continue
            if patient is not None and r["subject"].get("reference") != "Patient/" + patient:
                continue
            if status is not None and r["status"] != status:
                continue
            if _lastUpdated is not None:
                stamp = utc(r["meta"]["lastUpdated"])
                if stamp < since or (stamp == since and op == "gt"):
                    continue
            matches.append(r)
        url = request.url.include_query_params(snapshot=size)
        links = [{"relation": "self", "url": str(url)}]
        if offset + _count < len(matches):
            links.append({"relation": "next", "url": str(url.include_query_params(offset=offset+_count))})
        bundle = {"resourceType": "Bundle", "type": "searchset", "total": len(matches), "link": links,
                  "entry": [{"fullUrl": str(request.url_for("read", ref=r["id"])), "resource": r}
                            for r in matches[offset:offset+_count]]}
        return JSONResponse(bundle, media_type="application/fhir+json")

    @app.get("/mock/events")
    async def events(after: int = Query(0, ge=0), limit: int = Query(100, ge=1, le=1000),
                     through: int | None = None):
        end = len(feed.events) if through is None else through
        if not after <= end <= len(feed.events):
            raise HTTPException(409, "Source behind checkpoint or invalid event window")
        stop = min(end, after + limit)
        return JSONResponse({"after": after, "through": end, "previous": feed.digests[after],
                             "digest": feed.digests[stop],
                             "events": [{"sequence": i+1, "resource": feed.events[i]}
                                        for i in range(after, stop)]})

    @app.post("/mock/advance")
    async def advance():
        count = len(feed.changes)
        feed.append(feed.changes)
        feed.changes.clear()
        return {"published": count, "through": len(feed.events)}

    return app


@contextmanager
def serve(app):
    """Run the actual HTTP server on an ephemeral loopback port for tests."""
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        server = uvicorn.Server(uvicorn.Config(app, log_level="error", ws="none", access_log=False))
        thread = Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        thread.start()
        try:
            deadline = time.monotonic() + 10
            while not server.started:
                if not thread.is_alive() or time.monotonic() >= deadline:
                    raise RuntimeError("Mock failed to start")
                time.sleep(.01)
            yield sock.getsockname()[1]
        finally:
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--port", type=int, default=8765)
    cli.add_argument("--advanced", action="store_true", help="Restore the published demo after restart")
    args = cli.parse_args()
    source = demo()
    if args.advanced:
        source.append(source.changes)
        source.changes.clear()
    uvicorn.run(create_app(source), host="127.0.0.1", port=args.port, ws="none")
