-- Q3. How long do recalls stay open, by root cause? (Terminated recalls only)
select
    rc.root_cause_name,
    count(*) as terminated_recalls,
    median(f.days_to_termination) as median_days_to_termination
from {{ ref('fct_recall_event') }} f
join {{ ref('dim_root_cause') }} rc using (root_cause_code)
where f.days_to_termination is not null and f.days_to_termination >= 0
group by 1
having count(*) >= 5
order by 3 desc
