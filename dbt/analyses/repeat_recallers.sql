-- Q4. How concentrated are recalls? Share of recalls from firms with 5+ recalls.
-- openFDA counts one recall per product, so one event can hold many recalls;
-- recall_events counts distinct events as a check on that.
select
    d.is_repeat_recaller,
    count(distinct d.firm_key) as firms,
    count(*) as recalls,
    count(distinct f.event_id) as recall_events,
    round(100.0 * count(*) / sum(count(*)) over (), 1) as pct_of_recalls
from {{ ref('fct_recall_event') }} f
join {{ ref('dim_firm') }} d using (firm_key)
group by 1
order by 1 desc
