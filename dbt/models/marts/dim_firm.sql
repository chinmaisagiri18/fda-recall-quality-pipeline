-- One row per recalling firm (normalized name). Location = the firm's most recent recall.
with recalls as (
    select * from {{ ref('stg_openfda__drug_enforcement') }}
),

latest_per_firm as (
    select *
    from recalls
    qualify row_number() over (partition by firm_name_normalized order by report_date desc, recall_number desc) = 1
),

firm_stats as (
    select
        firm_name_normalized,
        count(*)                as lifetime_recalls,
        min(report_date)        as first_recall_report_date,
        max(report_date)        as last_recall_report_date
    from recalls
    group by 1
)

select
    {{ surrogate_key(['l.firm_name_normalized']) }}  as firm_key,
    l.firm_name_normalized,
    l.recalling_firm                                  as firm_display_name,
    l.city,
    l.state,
    l.country,
    s.lifetime_recalls,
    s.first_recall_report_date,
    s.last_recall_report_date,
    s.lifetime_recalls >= 5                           as is_repeat_recaller
from latest_per_firm l
join firm_stats s using (firm_name_normalized)
