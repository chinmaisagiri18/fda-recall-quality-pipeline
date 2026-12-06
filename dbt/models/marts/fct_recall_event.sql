{{
  config(
    materialized='incremental',
    unique_key='recall_number',
    incremental_strategy=('merge' if target.type == 'snowflake' else 'delete+insert'),
    on_schema_change='append_new_columns'
  )
}}
-- Fact table, one row per recall. Incremental: each run only re-processes recalls
-- loaded since the last run (minus a lookback), and merges them on recall_number,
-- so a recall that moves from Ongoing to Terminated is updated in place.

with recalls as (
    select * from {{ ref('int_recalls_enriched') }}
    {% if is_incremental() %}
    where loaded_at >= (
        select max(loaded_at) - interval '{{ var("incremental_lookback_days") }} days' from {{ this }}
    )
    {% endif %}
)

select
    recall_number,
    event_id,
    {{ surrogate_key(['firm_name_normalized']) }}   as firm_key,
    {{ surrogate_key(['product_description']) }}    as product_key,
    root_cause_code,
    classification,
    report_date,
    recall_initiation_date,
    center_classification_date,
    termination_date,
    status,
    root_cause_method,
    root_cause_confidence,
    is_injectable,
    is_closed,
    classification_level = 1                        as is_class_1,
    voluntary_mandated,
    distribution_pattern,
    reason_for_recall,
    days_to_classification,
    days_to_termination,
    1                                               as recall_count,
    loaded_at
from recalls
