{% for table,model in [('referrals','fact_referrals'),('referrals','mart_operations'),('actions','fact_followups'),('review_history','fact_quality_reviews'),('ehr_events','fact_synchronization_events'),('ehr_runs','mart_sync')] %}
select '{{ model }}' as mismatch
where (select count(*) from {{ source('desk',table) }}) <> (select count(*) from {{ ref(model) }})
union all
{% endfor %}
select 'contacts' where (select count(*) from {{ source('desk','actions') }}) <>
    (select coalesce(sum(contacts),0) from {{ ref('mart_operations') }})
union all
select 'links' from {{ ref('fact_synchronization_events') }} where (outcome='rejected') <> (referral_id is null)
union all
select 'activity' where (select count(*) from {{ source('desk','actions') }}) <>
    (select coalesce(sum(contacts),0) from {{ ref('mart_followups') }})
union all
select 'activity grain' from {{ ref('mart_followups') }}
group by action_date,outcome having count(*)>1 or max(contacted_referrals)>max(contacts)
