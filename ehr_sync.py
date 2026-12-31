"""One-way synchronization from the synthetic loopback event feed."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
from http.client import HTTPConnection, HTTPException
import json
import math
import sqlite3
import time
from urllib.parse import urlencode
import uuid

from ehr_mapping import START, advance_digest, canonical, to_record
from pipeline import ROOT, VersionConflict, apply_record, connect, run

UPSERT = (ROOT / "sql/upsert.sql").read_text()
OUTCOMES = ("inserted", "updated", "unchanged", "stale", "rejected")


class FeedError(Exception):
    """A page cannot be trusted. Leave the last committed checkpoint intact."""


class TemporaryFailure(FeedError):
    pass


def now():
    return datetime.now(timezone.utc).isoformat()


def initialize(db):
    for statement in (ROOT / "sql/ehr.sql").read_text().split(";"):
        if not statement.strip():
            continue
        if "CREATE VIEW IF NOT EXISTS" in statement and not isinstance(db, sqlite3.Connection):
            statement = statement.replace("CREATE VIEW IF NOT EXISTS", "CREATE OR REPLACE VIEW")
        run(db, statement)
    db.commit()


def fetch(port, params, timeout):
    # No proxies, redirects, remote URLs or credentials.
    conn = HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        conn.request("GET", "/mock/events?" + urlencode(params))
        response = conn.getresponse()
        if response.status in (408, 429, 500, 502, 503, 504):
            raise TemporaryFailure(f"HTTP {response.status}")
        if response.status != 200:
            raise FeedError(f"HTTP {response.status}")
        return json.loads(response.read())
    except (OSError, HTTPException) as exc:
        raise TemporaryFailure(type(exc).__name__) from exc
    except ValueError as exc:
        raise FeedError("Invalid response JSON") from exc
    finally:
        conn.close()


def validate(page, position, previous, through, limit):
    try:
        end = page["through"]
        entries = page["events"]
        if (type(end) is not int or end < position or (through is not None and end != through)
                or type(page["after"]) is not int or page["after"] != position
                or page["previous"] != previous or not isinstance(entries, list)
                or len(entries) != min(end-position, limit)):
            raise FeedError("Noncontiguous page, changed feed or unexpected snapshot")
        digest = previous
        for seq, event in enumerate(entries, position+1):
            if type(event["sequence"]) is not int or event["sequence"] != seq:
                raise FeedError("Event sequence gap")
            digest = advance_digest(digest, event["resource"])
        if digest != page["digest"]:
            raise FeedError("Page digest mismatch")
        return end
    except (KeyError, TypeError, ValueError) as exc:
        raise FeedError("Malformed event envelope") from exc


def checkpoint(db):
    saved = run(db, "SELECT position_id, digest FROM ehr_checkpoint WHERE singleton=1").fetchone()
    audited = run(db, "SELECT position_id, digest FROM ehr_events ORDER BY position_id DESC LIMIT 1").fetchone()
    if saved and saved != audited:
        raise FeedError("Checkpoint disagrees with event audit")
    if not saved and audited:
        # A missing pointer can be recovered only from a contiguous audit.
        if run(db, "SELECT COUNT(*) FROM ehr_events").fetchone()[0] != audited[0]:
            raise FeedError("Incomplete event audit")
        save_checkpoint(db, *audited)
    return audited or (0, START)


def save_checkpoint(db, position, digest):
    run(db, """INSERT INTO ehr_checkpoint VALUES (1,?,?,?)
               ON CONFLICT(singleton) DO UPDATE SET position_id=excluded.position_id,
               digest=excluded.digest, saved_utc=excluded.saved_utc""", (position, digest, now()))


def audit_event(db, run_id, event, digest):
    resource = event["resource"]
    payload = canonical(resource)
    fingerprint = sha256(payload.encode()).hexdigest()
    ref = version = stamp = reason = rejected = None
    try:
        record, version = to_record(resource)
        ref, stamp = record[0], record[-1]
        previous = run(db, """SELECT resource_hash FROM ehr_events WHERE referral_id=?
            AND (source_version=? OR source_utc=?) AND outcome<>'rejected' LIMIT 1""",
                       (ref, version, stamp)).fetchone()
        if previous and previous[0] != fingerprint:
            raise VersionConflict("Conflicting source version or timestamp")
        result = apply_record(db, record, UPSERT)
    except ValueError as exc:
        result, reason, rejected = "rejected", str(exc), payload
        if isinstance(resource, dict):
            meta = resource.get("meta")
            if isinstance(resource.get("id"), str):
                ref = resource["id"]
            if isinstance(meta, dict) and isinstance(meta.get("versionId"), str):
                version = meta["versionId"]
        # JSON-escaped payload remains available even for invalid text values.
        ref, version = (v if v and "\x00" not in v else None for v in (ref, version))
    run(db, """INSERT INTO ehr_events
        (position_id,run_id,referral_id,source_version,source_utc,received_utc,
         outcome,resource_hash,digest,reason,rejected_json) VALUES (?,?,?,?,?,?,?,?,?,?,?)""",
        (event["sequence"], run_id, ref, version, stamp, now(), result, fingerprint, digest, reason, rejected))
    return result


def sync_once(db, port=8765, *, limit=250, timeout=5.0, retries=3, backoff=.25, sleep=time.sleep):
    if (not 1 <= limit <= 1000 or not 1 <= port <= 65535 or not 0 <= retries <= 10
            or not math.isfinite(timeout) or timeout <= 0 or not math.isfinite(backoff) or backoff < 0):
        raise ValueError("Invalid port, page size, timeout or retry settings")
    initialize(db)
    run_id = uuid.uuid4().hex
    # Single writer. A running row at startup indicates an abrupt exit.
    run(db, "UPDATE ehr_runs SET state='interrupted', finished_utc=? WHERE state='running'", (now(),))
    run(db, "INSERT INTO ehr_runs(run_id,started_utc,state) VALUES (?,?,'running')", (run_id, now()))
    db.commit()
    totals = dict.fromkeys(OUTCOMES, 0)
    pages = attempts = 0
    through = None
    try:
        position, digest = checkpoint(db)
        start = position
        run(db, "UPDATE ehr_runs SET start_position=?,end_position=? WHERE run_id=?", (start, start, run_id))
        db.commit()
        while through is None or position < through:
            params = {"after": position, "limit": limit}
            if through is not None:
                params["through"] = through
            for retry in range(retries+1):
                try:
                    page = fetch(port, params, timeout)
                    break
                except TemporaryFailure:
                    if retry == retries:
                        raise
                    attempts += 1
                    sleep(min(30, backoff * 2**retry))
            through = validate(page, position, digest, through, limit)
            for event in page["events"]:
                digest = advance_digest(digest, event["resource"])
                outcome = audit_event(db, run_id, event, digest)
                totals[outcome] += 1
                position += 1
            if page["events"]:
                save_checkpoint(db, position, digest)
            pages += 1
            done = position == through
            run(db, """UPDATE ehr_runs SET inserted=?,updated=?,unchanged=?,stale=?,rejected=?,
                       end_position=?,pages=?,retries=?,state=?,finished_utc=? WHERE run_id=?""",
                (*totals.values(), position, pages, attempts, "complete" if done else "running",
                 now() if done else None, run_id))
            db.commit()
        return dict(**totals, start=start, end=position, pages=pages, retries=attempts)
    except BaseException as exc:
        db.rollback()
        reason = str(exc) if isinstance(exc, FeedError) else type(exc).__name__
        run(db, """UPDATE ehr_runs SET state='failed',finished_utc=?,error=?,retries=?
                   WHERE run_id=?""", (now(), reason, attempts, run_id))
        db.commit()
        raise


def poll(db, port, interval=0, **options):
    if interval < 0 or not math.isfinite(interval):
        raise ValueError("Invalid polling interval")
    while True:
        try:
            print(json.dumps(sync_once(db, port, **options)), flush=True)
        except TemporaryFailure as exc:
            if not interval:
                raise
            print(f"Poll failed ({exc}). Will retry from committed checkpoint.", flush=True)
        if not interval:
            return
        time.sleep(interval)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--port", type=int, default=8765)
    cli.add_argument("--interval", type=float, default=0, help="Seconds after each poll, zero runs once")
    cli.add_argument("--limit", type=int, default=250)
    cli.add_argument("--timeout", type=float, default=5)
    cli.add_argument("--retries", type=int, default=3)
    cli.add_argument("--backoff", type=float, default=.25)
    cli.add_argument("--review", action="store_true", help="List rejected event IDs and reasons, then exit")
    args = cli.parse_args()
    db = connect(ROOT / "referrals.db")
    try:
        if args.review:
            initialize(db)
            for item in run(db, "SELECT position_id,referral_id,reason FROM ehr_review ORDER BY position_id"):
                print(json.dumps(item))
        else:
            del args.review
            poll(db, **vars(args))
    except KeyboardInterrupt:
        pass
    except (FeedError, ValueError) as exc:
        cli.error(str(exc))
    finally:
        db.close()
