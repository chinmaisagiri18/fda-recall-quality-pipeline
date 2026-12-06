-- One root cause per distinct reason text. The LLM tag wins when present,
-- otherwise the keyword baseline, otherwise UNCLASSIFIED.
with tags as (
    select * from {{ ref('stg_recall_reason_classifications') }}
),

ranked as (
    select
        reason_hash,
        root_cause_code,
        confidence,
        method,
        row_number() over (
            partition by reason_hash
            order by case method when 'llm' then 1 when 'keyword' then 2 else 3 end
        ) as precedence
    from tags
)

select reason_hash, root_cause_code, confidence, method as root_cause_method
from ranked
where precedence = 1
