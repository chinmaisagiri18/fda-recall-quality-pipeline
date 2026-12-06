-- Recall grain, with root cause attached and the derived fields the marts need.
with recalls as (
    select * from {{ ref('stg_openfda__drug_enforcement') }}
),

root_cause as (
    select * from {{ ref('int_reason_root_cause') }}
)

select
    r.*,
    coalesce(rc.root_cause_code, 'UNCLASSIFIED')                    as root_cause_code,
    rc.confidence                                                    as root_cause_confidence,
    coalesce(rc.root_cause_method, 'none')                           as root_cause_method,
    {{ regex_contains('lower(r.product_description)', var('injectable_pattern')) }}
        or coalesce(r.routes, '') like '%INTRAVENOUS%'
        or coalesce(r.routes, '') like '%INTRAMUSCULAR%'
        or coalesce(r.routes, '') like '%SUBCUTANEOUS%'                as is_injectable,
    r.status in ('Terminated', 'Completed')                          as is_closed,
    {{ datediff_days('r.recall_initiation_date', 'r.center_classification_date') }} as days_to_classification,
    {{ datediff_days('r.recall_initiation_date', 'r.termination_date') }}           as days_to_termination
from recalls r
left join root_cause rc on r.reason_hash = rc.reason_hash
