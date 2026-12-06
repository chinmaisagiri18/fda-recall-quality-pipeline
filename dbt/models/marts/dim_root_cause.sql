select
    root_cause_code,
    root_cause_name,
    root_cause_group,
    definition,
    sort_order
from {{ ref('root_cause_taxonomy') }}
union all
select 'UNCLASSIFIED', 'Not yet classified', 'Other', 'No keyword or LLM tag yet.', 99
