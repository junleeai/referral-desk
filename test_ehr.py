"""Loopback-only tests. Legacy standard-library checks still work without the API packages."""
import asyncio
from contextlib import closing, redirect_stdout
from copy import deepcopy
from datetime import date
from http.client import HTTPConnection
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit

try:
    from fastapi.responses import Response
    from ehr_api import Feed, create_app, demo, serve
except ModuleNotFoundError as exc:
    if exc.name not in ("fastapi", "uvicorn"):
        raise
    raise unittest.SkipTest("Install requirements-local.txt for HTTP checks") from exc

from ehr_mapping import resources, to_record, to_resource, utc
from ehr_sync import FeedError, TemporaryFailure, checkpoint, fetch, poll, sync_once
from pipeline import SAMPLE, UPDATE, connect, log_contact, queue, sync
from verify_milestone_2 import recovery


def request(port, path, method="GET"):
    with closing(HTTPConnection("127.0.0.1", port, timeout=5)) as conn:
        conn.request(method, path)
        response = conn.getresponse()
        return response.status, json.loads(response.read())


class Integration(unittest.TestCase):
    def setUp(self):
        self.db = connect(":memory:")
        self.addCleanup(self.db.close)

    def test_api_read_search_and_pagination(self):
        with serve(create_app(demo())) as port:
            base = "/fhir/ServiceRequest"
            self.assertEqual(request(port, base+"/unknown")[0], 404)
            status, item = request(port, base+"/REF001")
            self.assertEqual((status, item["subject"]["reference"]), (200, "Patient/P101"))
            query = base+"?patient=P101&_count=1"
            _, page = request(port, query)
            self.assertEqual(page["total"], 2)
            self.assertEqual(page["entry"][0]["resource"], item)
            link = urlsplit(page["link"][1]["url"])
            path = link.path+"?"+link.query
            _, last = request(port, path)
            self.assertEqual(last["entry"][0]["resource"]["id"], "REF007")
            self.assertEqual(len(last["link"]), 1)
            self.assertEqual(request(port, base+"?offset=12")[1]["entry"], [])
            for invalid in ("_count=0", "_count=1001", "offset=-1"):
                self.assertEqual(request(port, base+"?"+invalid)[0], 422)
            self.assertEqual(request(port, base+"?_lastUpdated=bad")[0], 400)
            self.assertEqual(request(port, "/mock/advance", "POST")[1]["published"], 6)
            self.assertEqual(request(port, "/mock/advance", "POST")[1]["published"], 0)
            self.assertEqual(request(port, path)[0], 409)
            stamp = "2026-10-12T10:00:00Z"
            for op, total in (("ge", 2), ("gt", 1)):
                self.assertEqual(request(port, base+"?_lastUpdated="+op+stamp)[1]["total"], total)
            self.assertEqual(request(port, base+"?status=revoked&_id=REF013")[1]["total"], 1)
            self.assertEqual(request(port, base+"/REF001")[1]["status"], "completed")

    def test_csv_parity_transitions_and_note(self):
        feed = Feed(resources(SAMPLE), resources(UPDATE))
        with serve(create_app(feed)) as port, closing(connect(":memory:")) as oracle:
            first = sync_once(self.db, port, limit=4)
            self.assertEqual((first["inserted"], first["pages"]), (12, 3))
            sync(oracle, SAMPLE)
            self.assertEqual(queue(self.db), queue(oracle))
            for db in (self.db, oracle):
                log_contact(db, "REF003", "Staff A", "Requested", date(2026, 10, 15))
            before = self.db.execute("SELECT * FROM actions").fetchall()
            request(port, "/mock/advance", "POST")
            second = sync_once(self.db, port, limit=3)
            self.assertEqual((second["updated"], second["inserted"], second["pages"]), (3, 1, 2))
            sync(oracle, UPDATE)
            self.assertEqual(queue(self.db), queue(oracle))
            self.assertEqual(self.db.execute("SELECT * FROM actions").fetchall(), before)
            feed.append(demo().changes[-2:])
            sync_once(self.db, port, limit=1)
            self.assertEqual(self.db.execute("SELECT status FROM referrals WHERE referral_id IN "
                                             "('REF001','REF013') ORDER BY referral_id").fetchall(),
                             [("Completed",), ("Cancelled",)])
            self.assertEqual(sync_once(self.db, port)["start"], 18)
            self.assertEqual(self.db.execute("SELECT COUNT(*) FROM source_history").fetchone()[0], 18)

    def test_invalid_quarantined_valid_siblings_retained(self):
        valid = next(resources(SAMPLE))
        bad = [None, [], {"resourceType": "Patient"}, dict(valid, subject={}),
               dict(valid, id="bad_ref"), dict(valid, code=None), dict(valid, status="draft"),
               dict(valid, authoredOn="2028-01-01"), dict(valid, doNotPerform=True),
               dict(valid, performer=[]), dict(valid, extension=[]),
               dict(valid, meta={"versionId": "1", "lastUpdated": "2026-10-01"})]
        with serve(create_app(Feed([*bad, valid]))) as port:
            stats = sync_once(self.db, port)
            self.assertEqual((stats["inserted"], stats["rejected"]), (1, len(bad)))
            sync_once(self.db, port)
            review = self.db.execute("SELECT reason,rejected_json FROM ehr_review ORDER BY position_id").fetchall()
            self.assertTrue(all(x[0] for x in review))
            self.assertEqual([json.loads(r[1]) for r in review], bad)
            self.assertEqual(checkpoint(self.db)[0], len(bad)+1)

    def test_duplicate_late_conflict_and_reused_version(self):
        old = next(resources(SAMPLE))
        scheduled = next(resources(UPDATE))
        completed = demo().changes[-2]
        conflict = dict(scheduled, code={"text": "Other"})
        reused = deepcopy(completed)
        reused["meta"]["versionId"] = scheduled["meta"]["versionId"]
        deliveries = [scheduled, scheduled, old, conflict, reused, completed, scheduled]
        with serve(create_app(Feed(deliveries))) as port:
            stats = sync_once(self.db, port, limit=2)
            self.assertEqual([stats[k] for k in ("inserted", "updated", "unchanged", "stale", "rejected")],
                             [1, 1, 1, 2, 2])
            self.assertEqual(queue(self.db)[0]["status"], "Completed")
            self.assertEqual(self.db.execute("SELECT COUNT(*) FROM source_history").fetchone()[0], 2)

    def test_time_normalization_and_missing_data(self):
        self.assertEqual(utc("2026-10-02T00:15:00+02:00"), "2026-10-01T22:15:00Z")
        for value in ("2026-10-01T00:00:00", "2026-10-01T00:00:00.001Z", "2026-09-31T12:00:00Z"):
            with self.assertRaises(ValueError):
                utc(value)
        missing = list(resources(SAMPLE))[9]
        self.assertIsNone(to_record(missing)[0][1])
        self.assertIsNone(to_record(list(resources(SAMPLE))[7])[0][4])
        row, ver = to_record(missing)
        self.assertEqual(to_record(to_resource(row)), (row, ver))

    def test_real_timeout_and_503_backoff(self):
        app = create_app(demo())
        attempts = []

        @app.middleware("http")
        async def transient(request, call_next):
            attempts.append(request.url.path)
            if len(attempts) == 1:
                await asyncio.sleep(.35)
            elif len(attempts) < 4:
                return Response(status_code=503)
            return await call_next(request)

        waits = []
        with serve(app) as port:
            result = sync_once(self.db, port, timeout=.12, backoff=.2, sleep=waits.append)
        self.assertEqual(waits, [.2, .4, .8])
        self.assertEqual((result["inserted"], result["retries"]), (12, 3))

    def test_failure_after_page_restart_and_missing_checkpoint(self):
        with TemporaryDirectory() as temp, serve(create_app(demo())) as port:
            path = Path(temp)/"recovery.db"
            with closing(connect(path)) as db:
                def offline(port, params, timeout):
                    if params["after"]:
                        raise TemporaryFailure("HTTP 503")
                    return fetch(port, params, timeout)
                with patch("ehr_sync.fetch", offline), self.assertRaises(TemporaryFailure):
                    sync_once(db, port, limit=5, retries=2, backoff=0)
                self.assertEqual(db.execute("SELECT state,inserted,end_position,retries FROM ehr_runs").fetchone(),
                                 ("failed", 5, 5, 2))
            with closing(connect(path)) as db:
                self.assertEqual(sync_once(db, port)["inserted"], 7)
                db.execute("DELETE FROM ehr_checkpoint")
                db.commit()
                self.assertEqual(sync_once(db, port)["start"], 12)
                self.assertEqual(db.execute("SELECT position_id FROM ehr_checkpoint").fetchone(), (12,))
                db.execute("UPDATE ehr_checkpoint SET position_id=99")
                db.commit()
                with self.assertRaisesRegex(FeedError, "disagrees"):
                    sync_once(db, port)

    def test_checkpoint_write_failure(self):
        recovery(self.db)

    def test_gaps_digest_and_source_reset(self):
        with serve(create_app(demo())) as port:
            page = fetch(port, {"after": 0}, 3)
            broken = deepcopy(page)
            broken["events"][2]["sequence"] = 4
            for invalid in (broken, dict(page, digest="bad"), dict(page, events=[]), {}):
                with patch("ehr_sync.fetch", return_value=invalid), self.assertRaises(FeedError):
                    sync_once(self.db, port)
            self.assertEqual(queue(self.db), [])
            sync_once(self.db, port)
        with serve(create_app(Feed(reversed(list(resources(SAMPLE)))))) as port:
            with self.assertRaises(FeedError):
                sync_once(self.db, port)
        with serve(create_app(Feed([]))) as port:
            with self.assertRaisesRegex(FeedError, "409"):
                sync_once(self.db, port)
        self.assertEqual(checkpoint(self.db)[0], 12)

    def test_poll_interval_and_frozen_window(self):
        feed = demo()
        with serve(create_app(feed)) as port:
            def publish(port, params, timeout):
                page = fetch(port, params, timeout)
                if params["after"] == 0:
                    request(port, "/mock/advance", "POST")
                return page
            with patch("ehr_sync.fetch", publish):
                self.assertEqual(sync_once(self.db, port, limit=3)["end"], 12)
            with patch("ehr_sync.time.sleep", side_effect=KeyboardInterrupt) as pause, redirect_stdout(StringIO()):
                with self.assertRaises(KeyboardInterrupt):
                    poll(self.db, port, interval=2.5)
            pause.assert_called_once_with(2.5)
            self.assertEqual(checkpoint(self.db)[0], 18)
