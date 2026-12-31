"""Small, synthetic-only R4-inspired profile. No remote reference resolution."""
import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
import re

from pipeline import CLINICS, FIELDS, parse

BASE = "https://referral-desk.example/"
DOCUMENTS = BASE + "StructureDefinition/documents-complete"
SCHEDULED = BASE + "StructureDefinition/scheduled"
CODES = BASE + "CodeSystem/example-reasons"
ORGS = {clinic.replace("_", "-"): clinic for clinic in CLINICS}
STATUSES = {"Pending": "active", "Scheduled": "active", "Completed": "completed", "Cancelled": "revoked"}
UNKNOWN = {"display": "Patient identifier unavailable"}
START = "0" * 64


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def advance_digest(previous, resource):
    return sha256((previous + canonical(resource)).encode()).hexdigest()


def utc(value):
    if not isinstance(value, str) or not re.fullmatch(
            r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(Z|[+-](?:0[0-9]|1[0-3]):[0-5][0-9]|[+-]14:00)", value):
        raise ValueError("Expected timestamp with zone at whole seconds")
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise ValueError("Invalid source timestamp") from exc
    return dt.replace(tzinfo=None).isoformat() + "Z"


def to_resource(row):
    ref, patient, clinic, specialty, code, day, status, docs, stamp = row
    org = clinic.replace("_", "-")
    resource = {
        "resourceType": "ServiceRequest", "id": ref,
        "meta": {"versionId": re.sub(r"[-:]", "", stamp), "lastUpdated": stamp},
        "status": STATUSES[status], "intent": "order",
        "subject": {"reference": "Patient/" + patient} if patient else UNKNOWN.copy(),
        "requester": {"reference": "Practitioner/Staff-" + org[-1]},
        "performer": [{"reference": "Organization/" + org}],
        "code": {"text": specialty}, "authoredOn": day,
        "extension": [{"url": DOCUMENTS, "valueBoolean": docs == "yes"},
                      {"url": SCHEDULED, "valueBoolean": status == "Scheduled"}],
    }
    if code:
        resource["reasonCode"] = [{"coding": [{"system": CODES, "code": code}]}]
    return resource


def resources(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream)
        if next(reader, None) != FIELDS:
            raise ValueError("Unexpected CSV header")
        for row in reader:
            yield to_resource(parse(row))


def identifier(value):
    if not isinstance(value, str) or not re.fullmatch(r"[a-zA-Z0-9.-]{1,64}", value):
        raise ValueError("Missing or invalid logical ID")
    return value


def reference(obj, kind):
    value = obj["reference"]
    if not isinstance(value, str) or not value.startswith(kind + "/"):
        raise ValueError(f"Expected a relative {kind} reference")
    return identifier(value.split("/", 1)[1])


def single(items, field):
    if not isinstance(items, list) or len(items) != 1:
        raise ValueError(f"Expected one {field}")
    return items[0]


def to_record(resource):
    """Return a validated pipeline tuple and opaque source version, or a review reason."""
    try:
        r = resource
        if r["resourceType"] != "ServiceRequest" or r["intent"] != "order":
            raise ValueError("Expected ServiceRequest with order intent")
        if "modifierExtension" in r or r.get("doNotPerform", False) is not False:
            raise ValueError("Unsupported modifier or negative order")
        ref = identifier(r["id"])
        version = identifier(r["meta"]["versionId"])
        stamp = utc(r["meta"]["lastUpdated"])
        day = r["authoredOn"]
        if not isinstance(day, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", day):
            raise ValueError("Expected authoredOn as YYYY-MM-DD")
        patient = "" if r["subject"] == UNKNOWN else reference(r["subject"], "Patient")
        reference(r["requester"], "Practitioner")
        org = reference(single(r["performer"], "performer"), "Organization")
        if org not in ORGS:
            raise ValueError("Unknown organization")
        specialty = r["code"]["text"]
        code = ""
        if "reasonCode" in r:
            reason = single(r["reasonCode"], "reasonCode")
            coding = single(reason["coding"], "reason coding")
            if coding["system"] != CODES:
                raise ValueError("Unsupported reason code system")
            code = coding["code"]
            if not isinstance(code, str) or not code.strip():
                raise ValueError("Invalid reason code")
        if not isinstance(specialty, str):
            raise ValueError("Invalid specialty")
        flags = {}
        if not isinstance(r["extension"], list):
            raise ValueError("Invalid extension list")
        for ext in r["extension"]:
            key, value = ext["url"], ext["valueBoolean"]
            if key not in (DOCUMENTS, SCHEDULED) or key in flags or type(value) is not bool:
                raise ValueError("Unexpected, duplicate or invalid extension")
            flags[key] = value
        status = {"active": "Pending", "revoked": "Cancelled", "completed": "Completed"}.get(r["status"])
        if not status or (flags[SCHEDULED] and status != "Pending"):
            raise ValueError("Unsupported status or inconsistent scheduling")
        if flags[SCHEDULED]:
            status = "Scheduled"
        row = [ref, patient, ORGS[org], specialty, code, day, status,
               "yes" if flags[DOCUMENTS] else "no", stamp]
        if any("\x00" in item for item in row):
            raise ValueError("Invalid text character")
        return parse(row), version
    except KeyError as exc:
        raise ValueError(f"Missing field {exc.args[0]}") from exc
    except (TypeError, AttributeError, IndexError) as exc:
        raise ValueError("Malformed resource structure") from exc
