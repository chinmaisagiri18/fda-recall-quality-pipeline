-- Latest tag per reason text and method.
select
    reason_hash,
    upper(root_cause_code)            as root_cause_code,
    cast(confidence as double)        as confidence,
    method,
    model,
    cast(classified_at as timestamp)  as classified_at
from {{ source('raw', 'recall_reason_classifications') }}
qualify row_number() over (partition by reason_hash, method order by classified_at desc) = 1
