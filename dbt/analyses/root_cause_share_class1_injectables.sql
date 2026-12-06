-- Q1. Which root causes drive Class I (most serious) recalls of injectables,
-- compared with all drug recalls, over the last five full years?
with base as (
    select f.*, rc.root_cause_name
    from {{ ref('fct_recall_event') }} f
    join {{ ref('dim_root_cause') }} rc using (root_cause_code)
    where extract(year from f.report_date) between extract(year from current_date) - 5
                                               and extract(year from current_date) - 1
)
select
    root_cause_name,
    cast(sum(case when is_injectable and is_class_1 then 1 else 0 end) as integer) as class1_injectable_recalls,
    round(100.0 * sum(case when is_injectable and is_class_1 then 1 else 0 end)
          / nullif(sum(sum(case when is_injectable and is_class_1 then 1 else 0 end)) over (), 0), 1) as pct_of_class1_injectable,
    count(*) as all_recalls_last_5y,
    round(100.0 * count(*) / sum(count(*)) over (), 1) as pct_of_all_last_5y
from base
group by 1
order by 2 desc
