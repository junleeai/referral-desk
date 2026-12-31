{% macro summary(keys) %}
select {{ keys }}, count(*) as total,
       {% for col in ['pending','scheduled','completed','cancelled','overdue','today','flagged','documents','missing_id','missing_code','duplicates','contacts'] %}
       sum({{ col }}) as {{ col }},
       {% endfor %}
       sum(age_days*pending) as pending_days
from {{ ref('mart_operations') }}
group by {{ keys }}
{% endmacro %}
