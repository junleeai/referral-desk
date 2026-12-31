{% for mart,key in [('executive','check_date'),('clinic','clinic'),('specialty','specialty'),('aging','age_band'),('creation','created_date')] %}
select '{{ mart }}' as mismatch
from {{ ref('mart_' ~ mart) }} m full join (
    select {{ key }},count(distinct referral_id) as n,
           count(*) filter(where status='Pending') as backlog,
           count(*) filter(where due_date<check_date) as late,
           count(*) filter(where documents+duplicates+missing_code+missing_id>0) as issues
    from {{ ref('mart_operations') }} group by 1
) t using({{ key }})
where total is distinct from n or pending <> backlog or overdue <> late or flagged <> issues
{{ 'union all' if not loop.last }}
{% endfor %}
