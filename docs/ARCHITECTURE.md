# ReferralDesk architecture

[Overview](../README.md) · [Local walkthrough](../START_HERE.md) · [Workflow](#workflow-comparison) · [Sync](#synchronization) · [Schema](#operational-database) · [Analytics](#analytics-engineering)

All inputs are synthetic. Each figure links to its scalable SVG. Expand the Mermaid source to inspect the flow in GitHub or edit the corresponding block in this file. The SVGs were rendered locally with Mermaid 11.17.2 using text labels and a white background. No renderer is required to run the application.

## Public demonstration

The [read-only entry point](../public_app.py) imports the shared presentation and metric functions. It only loads the three synthetic files in demo_data through [public_data.py](../public_data.py). Each session owns its cached data. There is no path from the sidebar to the staff application. The diagrams below describe the separate research workspace.

## End-to-end system

[![Synthetic records enter through a local EHR or CSV importer. A shared database supports staff work and PostgreSQL reporting.](diagrams/system.svg)](diagrams/system.svg)

The source can be a small fixture or a generated batch. The ingestion routes share [version rules](../pipeline.py). Use one writer per feed. The operational application runs on either database. Reporting uses a frozen PostgreSQL source in a separate verification workspace. The [Streamlit analytics views](DASHBOARDS.md) read immutable CSV releases. They have no write path to staff records. The source diagrams retain the earlier HTML reporting path.

<details><summary>Mermaid source for the system</summary>

```mermaid
flowchart LR
    A["Synthetic data"] --> B["Mock EHR and poller"]
    A --> C["CSV importer"]
    C --> E[("SQLite or PostgreSQL")]
    B --> E
    E <--> F["Streamlit worklist"]
    E -->|PostgreSQL| G["dbt marts"]
    G --> H["CSV and HTML"]
    classDef source fill:#EAF1FC,stroke:#42649A,color:#16365D
    classDef result fill:#DDF4EE,stroke:#177669,color:#124B44
    class A,B,C source
    class F,H result
```

</details>

## Workflow comparison

[![The spreadsheet route relies on copying, reconciling and checking rows. The proposed route uses sync and queues. Both require staff review.](diagrams/workflow.svg)](diagrams/workflow.svg)

The manual route abstracts the coordination problem that motivated the project. Its basic and enhanced variants are [hypothetical baselines](SPREADSHEET_BASELINE.md). It is not a reconstruction of any employer's workflow. During the modeled integration outage, manual source access remains available. The [experiment](EXPERIMENTAL_DESIGN.md) scores identification separately from staff inspection and never models completed outreach.

<details><summary>Mermaid source for the workflow comparison</summary>

```mermaid
flowchart TB
    A["Same referrals, updates and staff tasks"]
    A --> B["Shared spreadsheet"]
    A --> C["Proposed worklist"]
    B --> D["Copy and reconcile source rows"]
    D --> E["Check dates manually or with formulas"]
    C --> F["Sync versions and preserve staff notes"]
    F --> G["Filter due and quality queues"]
    E --> H["Staff inspect cases within a fixed budget"]
    G --> H
    H --> I["Measure missed and uninspected work"]
    classDef manual fill:#FFF0D9,stroke:#A9651D,color:#6C4011
    classDef central fill:#DDF4EE,stroke:#177669,color:#124B44
    class B,D,E manual
    class C,F,G central
```

</details>

## Synchronization

[![The client validates each numbered page, applies valid newer versions, audits rejected or unchanged events and commits the checkpoint with the page.](diagrams/sync.svg)](diagrams/sync.svg)

Current-resource search and [delivery retrieval](EHR_API.md) have different purposes. The poller consumes an ordered mock event feed bounded at the start of the poll. Delivery position establishes continuity. Source timestamps determine which row is current. The [client](../ehr_sync.py) retries transient failures with bounded exponential backoff. A failed page leaves earlier committed pages intact. A malformed individual resource remains available for review. A failed poll is logged separately.

<details><summary>Mermaid source for synchronization</summary>

```mermaid
flowchart TB
    A["Read committed checkpoint"] --> B["Fetch next EHR page"]
    B --> C{"Page intact?"}
    C -->|Invalid page or failed request| D["Log failure and keep last checkpoint"]
    C -->|Yes| E{"Resource and version"}
    E -->|Newer| F["Save current row and history"]
    E -->|Replay or stale| G["Keep current row"]
    E -->|Invalid or conflicting| H["Keep payload and reason"]
    F --> I["Audit deliveries and count outcomes"]
    G --> I
    H --> I
    I --> J["Commit page and checkpoint together"]
    J --> K["Fetch remaining pages or finish"]
    classDef alert fill:#FFF0D9,stroke:#A9651D,color:#6C4011
    classDef good fill:#DDF4EE,stroke:#177669,color:#124B44
    class D,H alert
    class J good
```

</details>

## Operational database

[![Physical keys connect clinics, referrals, source history, actions, contact details, EHR runs and events. Reviews and checkpoints use logical links.](diagrams/database.svg)](diagrams/database.svg)

Solid edges are declared foreign keys. Dotted edges are application lookups. The diagram shows selected columns. A review targets **either** a referral version or a rejected position depending on kind. Its key also includes source stamp, duplicate flag and revision. The checkpoint stores the last committed position and digest. An event's reported referral ID can be invalid, so there is no required referral foreign key on the audit. The worklist view joins only the latest staff action per referral.

[Core schema](../sql/schema.sql) · [Integration schema](../sql/ehr.sql) · [Staff and review schema](../sql/operations.sql)

<details><summary>Mermaid source for operational relationships</summary>

```mermaid
erDiagram
    direction TB
    clinics ||--o{ referrals : receives
    referrals ||--o{ source_history : versions
    referrals ||--o{ actions : contacts
    actions ||--o| contact_details : describes
    ehr_runs ||--o{ ehr_events : records
    ehr_events |o..o| ehr_checkpoint : positions
    referrals |o..o{ review_history : referral
    ehr_events |o..o{ review_history : rejection
    clinics {
        text clinic_id PK
    }
    referrals {
        text referral_id PK
        text clinic_id FK
        text status
    }
    source_history {
        text referral_id PK,FK
        text updated_at_utc PK
    }
    actions {
        text action_id PK
        text referral_id FK
        text next_contact
    }
    contact_details {
        text action_id PK,FK
        text outcome
    }
    ehr_runs {
        text run_id PK
    }
    ehr_events {
        bigint position_id PK
        text run_id FK
        text outcome
    }
    ehr_checkpoint {
        int singleton PK
        bigint position_id
    }
    review_history {
        text kind PK
        text item PK
        text source_stamp PK
        int duplicate_flag PK
        int revision PK
    }
```

</details>

## Analytics engineering

The [dashboard preparation script](../prepare_dashboards.py) can use the dbt operations baseline or regenerate the same referral snapshot with the SQLite worklist. Both must match the pinned CSV hash. The controlled workflow and held-out matching studies feed separate files. The [metric layer](../dashboards.py) supplies filtered aggregates to [Streamlit and Plotly](../dashboard_ui.py). Keeping experiments independent prevents multiplying referral records by simulation runs.

[![The PostgreSQL worklist feeds referral facts and dimensions. Contact counts are grouped before joining. Review and delivery histories stay separate.](diagrams/analytics.svg)](diagrams/analytics.svg)

The SQL transformations run in PostgreSQL under a dedicated analytics schema. The diagram groups models by purpose. Dimensions supply clinic labels, creation dates, specialties and allowed statuses. The current case fact also supplies trusted links for eligible event IDs. Reviews are reduced to the latest revision per reviewed item version. Keeping child events separate prevents multiple deliveries or staff actions from multiplying referral counts. See the [full lineage and table grains](DATA_MODEL.md), [SQL tests](../analytics/tests/) and [KPI contracts](KPI_DICTIONARY.md).

<details><summary>Mermaid source for reporting</summary>

```mermaid
flowchart TB
    A["Frozen PostgreSQL source"] --> B["Stage worklist and derive due dates"]
    A --> C["Staff contacts"]
    A --> D["Review revisions"]
    A --> E["Stage EHR events"]
    B --> F["Current referral fact"]
    C --> G["Follow-up fact"]
    D --> H["Review fact"]
    E --> I["Delivery fact"]
    F --> J["Operations detail"]
    K["Clinic and date dimensions"] --> J
    G -->|Group by referral| J
    G --> L["Activity by day"]
    H --> M["Reviewed versions"]
    I --> N["Sync by run"]
    J --> O["Executive, clinic, specialty, age and intake marts"]
    classDef result fill:#DDF4EE,stroke:#177669,color:#124B44
    class J,L,M,N,O result
```

</details>
