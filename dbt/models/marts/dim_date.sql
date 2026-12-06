-- Calendar from 2004 (covers recall initiation dates before the first June 2012 report) to the end of next year.
with spine as (
    {{ date_spine('2004-01-01', "cast(current_date + interval '400 days' as date)") }}
)

select
    date_day,
    extract(year from date_day)                     as year,
    extract(quarter from date_day)                  as quarter,
    extract(month from date_day)                    as month,
    cast(date_trunc('month', date_day) as date)     as month_start,
    cast(extract(year from date_day) as varchar) || '-Q' || cast(extract(quarter from date_day) as varchar) as year_quarter
from spine
