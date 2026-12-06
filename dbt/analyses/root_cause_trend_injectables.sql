-- Q2. Which injectable root causes are rising? Last 3 full years vs the 3 before.
with yearly as (
    select extract(year from report_date) as yr, root_cause_code, count(*) as recalls
    from {{ ref('fct_recall_event') }}
    where is_injectable
    group by 1, 2
),
windows as (
    select
        root_cause_code,
        cast(sum(case when yr between extract(year from current_date) - 3 and extract(year from current_date) - 1 then recalls else 0 end) as integer) as recent_3y,
        cast(sum(case when yr between extract(year from current_date) - 6 and extract(year from current_date) - 4 then recalls else 0 end) as integer) as prior_3y
    from yearly
    group by 1
)
select w.root_cause_code, rc.root_cause_name, recent_3y, prior_3y,
       recent_3y - prior_3y as change,
       round(100.0 * (recent_3y - prior_3y) / nullif(prior_3y, 0), 0) as pct_change
from windows w join {{ ref('dim_root_cause') }} rc using (root_cause_code)
where recent_3y + prior_3y > 0
order by change desc
