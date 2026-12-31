# ReferralDesk

**Multi-Clinic Referral Management & Healthcare Analytics Platform**

## Problem and scope

Healthcare referral administration experience inspired this fictional multi-clinic workflow. Manual updates and follow-up checks made omissions and delays difficult to spot. The prototype explores a centralized alternative using fictional data. The historical workflow motivates the project. Its performance has never been measured here.

**Primary question.** Can a shared referral worklist identify pending follow-ups and incomplete records while preserving staff actions across repeated imports?

| User | Decision | Evidence needed |
|---|---|---|
| Referral coordinator | Which referral should I check today? | Clinic, due date, status, last contact and action history |
| Data quality reviewer | What needs correction at the source? | Missing fields, incomplete documentation and plausible duplicates |
| Operations lead | Where is work accumulating? | Pending volume, due share, issue counts and age by clinic |

## Current architecture

A CSV importer and a simulated EHR polling client share Python validation and SQL version checks. SQLite and PostgreSQL support the operational worklist. Staff records remain separate from accepted source versions. A Streamlit application provides follow-up, review and sync monitoring. A separate dbt project builds PostgreSQL reporting tables for HTML dashboards and CSV exports. See the [architecture diagrams](docs/ARCHITECTURE.md) and [controlled comparison](docs/MILESTONE_5_REPORT.md).

## Data contract

| Field | Rule |
|---|---|
| referral_id | Stable, nonempty global referral key. Distinct from patient ID. |
| patient_id | Synthetic key. A blank becomes a review issue. Multiple referrals are allowed. |
| clinic_id | One of Clinic_A, Clinic_B, Clinic_C, Clinic_D. |
| specialty | Nonempty destination specialty. |
| diagnosis_code | Optional string. Missing values trigger review. No automatic coding corrections. |
| created_date | ISO date. Cannot follow the source update date. |
| status | Pending, Scheduled, Completed or Cancelled. |
| documents_complete | yes or no. A no triggers review. |
| updated_at_utc | UTC timestamp with second precision, for example 2026-10-10T12:00:00Z. |

Source updates replace the entire source record only when newer. Same timestamp plus identical payload is a replay. Conflicting current versions reject the whole batch. Old versions are ignored. Absence from a batch does not delete a referral. A single ingestion writer is assumed.

## Operational definitions

- Count one current record per referral ID. Flagged duplicates remain in totals.
- Pending follow-up is due on or before the chosen check date. Default due date is creation plus seven calendar days. The latest staff action may override it. This is a demo policy, never a clinical urgency rule.
- The initial duplicate heuristic groups nonblank patient IDs with the same clinic, specialty and creation day. It flags both records. Distinguish flagged rows from suspected pairs.
- Data quality review is the union of missing patient ID, missing code, missing documents and duplicate flags. The check date does not reconstruct historical state.
- Report pending share using all current referrals. Report due share among pending referrals. Return unavailable for a zero denominator.
- A missing identifier can prevent safe follow-up. Surface that condition instead of inventing a patient identity.

## Deliberate limitations

Clinic filtering is not access control. Staff aliases are self-reported. The local watcher polls CSV files and must be started by the operator. The local mock exposes a FHIR-inspired subset. No live Epic connection, full FHIR conformance, complete audit guarantee or measured organizational benefit is claimed. Production authentication, authorization, privacy review, concurrency design and deployment are out of scope.
