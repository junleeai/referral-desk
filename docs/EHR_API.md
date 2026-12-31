# Local referral API and FHIR-to-SQL mapping

This is a fictional, read-only referral API with one simulation control. FastAPI serves one process at `http://127.0.0.1:8765`. The client connects only to IPv4 loopback. `GET /openapi.json` lists the routes and query parameters. The JSON examples and mapping below define the restricted payload shapes. There are no external reference lookups or interactive documentation assets.

## Requests and responses

Start `python ehr_api.py` from the project directory with the dependencies installed. These examples use the original 12-row demo before advancing the source.

```bash
curl -s 'http://127.0.0.1:8765/fhir/ServiceRequest/REF001'
```

```json
{
  "resourceType": "ServiceRequest",
  "id": "REF001",
  "meta": {"versionId": "20261001T140000Z", "lastUpdated": "2026-10-01T14:00:00Z"},
  "status": "active",
  "intent": "order",
  "subject": {"reference": "Patient/P101"},
  "requester": {"reference": "Practitioner/Staff-A"},
  "performer": [{"reference": "Organization/Clinic-A"}],
  "code": {"text": "Cardiology"},
  "authoredOn": "2026-10-01",
  "extension": [
    {"url": "https://referral-desk.example/StructureDefinition/documents-complete", "valueBoolean": true},
    {"url": "https://referral-desk.example/StructureDefinition/scheduled", "valueBoolean": false}
  ],
  "reasonCode": [{"coding": [{"system": "https://referral-desk.example/CodeSystem/example-reasons", "code": "I10"}]}]
}
```

```bash
curl -s 'http://127.0.0.1:8765/fhir/ServiceRequest?patient=P101&_count=1'
curl -s 'http://127.0.0.1:8765/fhir/ServiceRequest?status=active&_lastUpdated=ge2026-10-07T00:00:00Z'
curl -s 'http://127.0.0.1:8765/fhir/ServiceRequest?_id=REF003'
```

Search returns the latest valid records in logical ID order. Each entry contains a full resource and URL. The first query matches REF001 and REF007. Follow the URL with relation `next` for REF007. The following excerpt omits the entry array.

```json
{
  "resourceType": "Bundle",
  "type": "searchset",
  "total": 2,
  "link": [
    {"relation": "self", "url": "http://127.0.0.1:8765/fhir/ServiceRequest?patient=P101&_count=1&snapshot=12"},
    {"relation": "next", "url": "http://127.0.0.1:8765/fhir/ServiceRequest?patient=P101&_count=1&snapshot=12&offset=1"}
  ]
}
```

| Parameter | Mock behavior |
|---|---|
| `patient`, `_id`, `status` | Exact bare patient ID, referral ID and R4 request status. Filters combine with AND. |
| `_lastUpdated` | `ge` includes the given instant and `gt` excludes it. Use a whole-second zoned timestamp. URL-encode a plus sign as `%2B`. |
| `_count` | Page size from 1 to 1,000, default 50. |
| `offset`, `snapshot` | Local paging parameters. Offset starts at zero. If the event count changes between pages the server returns 409. Restart the search. |

Read and search use `application/fhir+json`. A missing logical ID returns 404. No matches returns 200 with an empty entry array. Invalid date filters return 400 and invalid numeric query bounds return 422. Errors are FastAPI JSON responses. Unsupported query keys are ignored. The API does not provide general FHIR search semantics.

## Simulation and synchronization routes

```bash
curl -s -X POST 'http://127.0.0.1:8765/mock/advance'
```

```json
{"published": 6, "through": 18}
```

One call publishes the four bundled updates, then completion of REF001 and cancellation of REF013. Repeat calls publish zero. A restart returns the in-memory source to the initial state unless started with `python ehr_api.py --advanced`. Restore the same scenario before resuming the client. A source behind the checkpoint returns 409.

```bash
curl -s 'http://127.0.0.1:8765/mock/events?after=12&limit=2'
curl -s 'http://127.0.0.1:8765/mock/events?after=14&limit=2&through=18'
curl -s 'http://127.0.0.1:8765/mock/events?after=18&limit=2'
```

The first query returns deliveries 13 and 14. Each event contains `sequence` and `resource`. The client sends the same inclusive upper bound on later pages so newly published events wait for the next poll. The last query returns this idle page.

```json
{
  "after": 18,
  "through": 18,
  "previous": "ada33c36f2d7064bbe983fc8cdd53af093b6ed400a05fefe532268c5113b27b9",
  "digest": "ada33c36f2d7064bbe983fc8cdd53af093b6ed400a05fefe532268c5113b27b9",
  "events": []
}
```

The feed defaults to `after=0` and `limit=100` with a maximum of 1,000 events. The default upper bound is the current event count. `previous` identifies the prefix up to the exclusive cursor and `digest` covers the prefix through this page. Start with 64 zeros, then take SHA-256 of the previous hex string followed by the sorted compact Python JSON representation of each resource. This detects accidental feed changes. It provides no authentication. These routes, delivery sequence numbers and digests are custom simulation features.

## R4 fields and local decisions

The field names and permissible reference targets were checked against [HL7 R4 ServiceRequest](https://hl7.org/fhir/R4/servicerequest.html) and its [detailed definitions](https://hl7.org/fhir/R4/servicerequest-definitions.html). The mock imposes additional requirements so the nine SQL fields can be populated unambiguously.

| Source path | SQL destination | Local restriction or conversion |
|---|---|---|
| `resourceType`, `intent` | Validation only | ServiceRequest and order only. Reject negative orders and modifierExtension. |
| `id` | `referrals.referral_id` | Required global key for this single feed. The same patient can have multiple orders. |
| `subject.reference` | `patient_id` | Strip `Patient/`. Only the exact display-only marker `{"display":"Patient identifier unavailable"}` becomes NULL and triggers worklist review. Missing subject goes to the rejection queue. |
| `requester.reference` | Validation only | A relative Practitioner reference. Source practitioner and local staff alias are different concepts. |
| `performer[0].reference` | `clinic_id` | Exactly one Organization. Clinic-A through Clinic-D map to Clinic_A through Clinic_D. |
| `code.text` | `specialty` | Required destination specialty. |
| `reasonCode[0].coding[0].code` | `diagnosis_code` | Optional single illustrative reason in the local example system. Absence becomes NULL and a quality flag. No coding validation or clinical inference. |
| `authoredOn` | `created_date` | Require an ISO calendar date no later than the UTC version date. This is a local creation-date proxy. |
| `status` and scheduled extension | `status` | active + false → Pending, active + true → Scheduled, completed → Completed, revoked → Cancelled. Both terminal states require false. |
| documents-complete extension | `documents_complete` | Boolean true → yes, false → no. |
| `meta.lastUpdated` | `updated_at_utc`, source history and event audit | Required timestamp with Z or numeric offset, normalized to UTC seconds. Reject fractional seconds to avoid version collisions. |
| `meta.versionId` | `ehr_events.source_version` | Required opaque version. The mock derives it from the UTC timestamp. Ordering uses normalized time and delivery uses sequence. |

The two boolean [extensions](https://hl7.org/fhir/R4/extensibility.html) in the example are mandatory local conventions. Scheduling is distinct from [R4 request status](https://hl7.org/fhir/R4/codesystem-request-status.html). Reject draft, on-hold, unknown, entered-in-error, inconsistent scheduling and unexpected extensions. Each referral is a full replacement. The source simulates plausible transitions without enforcing a clinical state machine.

See [R4 metadata](https://hl7.org/fhir/R4/resource.html), [data types](https://hl7.org/fhir/R4/datatypes.html), [references](https://hl7.org/fhir/R4/references.html), [search](https://hl7.org/fhir/R4/search.html) and [bundles](https://hl7.org/fhir/R4/bundle.html). Only relative, synthetic references are supported. Identifiers use 1–64 letters, digits, dots or hyphens. The example URLs are identifiers only. There are no patient, practitioner or organization endpoints, terminology services, history interactions, deletes, FHIR writes, subscriptions, capability statement or conformance certification. Unmapped ordinary fields such as priority, occurrence and supportingInfo are ignored. No live EHR or patient system is involved.
