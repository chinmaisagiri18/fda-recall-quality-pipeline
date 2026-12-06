-- Raw rows held out of the pipeline because they fail a key check, with the
-- reason. Reviewed rather than dropped silently; they flow through automatically
-- once FDA corrects them in a later weekly load.
with source as (
    select * from {{ source('raw', 'drug_enforcement') }}
    where product_type is null or upper(product_type) = 'DRUGS'
),

checked as (
    select
        *,
        case
            when recall_number is null                               then 'missing recall_number'
            when {{ parse_openfda_date('report_date') }} is null     then 'unparseable report_date'
        end as quarantine_reason
    from source
)

select
    quarantine_reason,
    recall_number,
    event_id,
    recalling_firm,
    product_description,
    reason_for_recall,
    report_date,
    cast(_loaded_at as timestamp) as loaded_at
from checked
where quarantine_reason is not null
qualify row_number() over (
    partition by coalesce(recall_number, event_id || '|' || coalesce(product_description, ''))
    order by _loaded_at desc
) = 1
