-- Pre-aggregated trend table for the Tableau dashboard.
select
    cast(date_trunc('month', f.report_date) as date) as report_month,
    f.root_cause_code,
    rc.root_cause_name,
    rc.root_cause_group,
    f.classification,
    f.is_injectable,
    count(*)                                       as recalls,
    sum(case when f.is_class_1 then 1 else 0 end)  as class_1_recalls,
    count(distinct f.firm_key)                     as firms
from {{ ref('fct_recall_event') }} f
left join {{ ref('dim_root_cause') }} rc using (root_cause_code)
group by 1, 2, 3, 4, 5, 6
