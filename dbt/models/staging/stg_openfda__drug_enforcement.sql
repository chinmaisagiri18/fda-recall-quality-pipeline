-- Latest version of each recall, typed and cleaned. One row per recall_number.
with source as (
    select * from {{ source('raw', 'drug_enforcement') }}
    where (product_type is null or upper(product_type) = 'DRUGS')
      -- rows without a business key go to stg_openfda__quarantine
      and recall_number is not null
      and {{ parse_openfda_date('report_date') }} is not null
),

latest as (
    select *
    from source
    qualify row_number() over (partition by recall_number order by _loaded_at desc, record_hash) = 1
)

select
    recall_number,
    event_id,
    status,
    classification,
    case classification when 'Class I' then 1 when 'Class II' then 2 when 'Class III' then 3 end
                                                                as classification_level,
    trim(recalling_firm)                                        as recalling_firm,
    {{ normalize_firm_name('recalling_firm') }}                 as firm_name_normalized,
    city,
    upper(state)                                                as state,
    country,
    product_description,
    product_quantity,
    code_info,
    reason_for_recall,
    reason_hash,
    distribution_pattern,
    voluntary_mandated,
    initial_firm_notification,
    openfda_brand_name                                          as brand_names,
    openfda_generic_name                                        as generic_names,
    openfda_route                                               as routes,
    {{ parse_openfda_date('recall_initiation_date') }}          as recall_initiation_date,
    {{ parse_openfda_date('center_classification_date') }}      as center_classification_date,
    {{ parse_openfda_date('termination_date') }}                as termination_date,
    {{ parse_openfda_date('report_date') }}                     as report_date,
    record_hash,
    cast(_loaded_at as timestamp)                               as loaded_at
from latest
