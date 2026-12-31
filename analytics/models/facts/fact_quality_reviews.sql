select kind, item, source_stamp, duplicate_flag, revision, state,
       logged_utc::timestamptz as review_time,
       case when kind='referral' then item end as referral_id,
       case when kind='event' then item::bigint end as position_id,
       revision=max(revision) over (partition by kind,item,source_stamp,duplicate_flag) as is_latest
from {{ source('desk','review_history') }}
