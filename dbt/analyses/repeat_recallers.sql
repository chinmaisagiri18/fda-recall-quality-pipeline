-- Q4. How concentrated are recalls? Share of recalls from firms with 5+ recalls.
select
    d.is_repeat_recaller,
    count(distinct d.firm_key) as firms,
    count(*) as recalls,
    round(100.0 * count(*) / sum(count(*)) over (), 1) as pct_of_recalls
from {{ ref('fct_recall_event') }} f
join {{ ref('dim_firm') }} d using (firm_key)
group by 1
order by 1 desc
