select kind,item,source_stamp,duplicate_flag
from {{ ref('fact_quality_reviews') }}
group by 1,2,3,4
having count(*) <> count(distinct revision) or sum(is_latest::int) <> 1
   or min(revision) <> 1 or max(revision) <> count(*)
   or bool_or((referral_id is null)=(position_id is null))
