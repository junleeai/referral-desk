select kind, count(*) as reviewed_versions, count(*) filter(where state='Resolved') as resolved
from {{ ref('fact_quality_reviews') }}
where is_latest
group by kind
