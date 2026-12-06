-- One row per distinct product description, with dosage-form and route flags.
with products as (
    select
        product_description,
        max(brand_names)    as brand_names,
        max(generic_names)  as generic_names,
        max(routes)         as routes,
        max(case when is_injectable then 1 else 0 end) = 1 as is_injectable
    from {{ ref('int_recalls_enriched') }}
    group by 1
)

select
    {{ surrogate_key(['product_description']) }} as product_key,
    product_description,
    brand_names,
    generic_names,
    routes,
    is_injectable,
    case
        when is_injectable                                                         then 'Injectable'
        when {{ regex_contains('lower(product_description)', '(tablet|caplet)') }} then 'Tablet'
        when {{ regex_contains('lower(product_description)', 'capsule') }}         then 'Capsule'
        when {{ regex_contains('lower(product_description)', '(cream|ointment|gel|lotion|topical)') }} then 'Topical'
        when {{ regex_contains('lower(product_description)', '(solution|suspension|syrup|liquid)') }}  then 'Oral/other liquid'
        when {{ regex_contains('lower(product_description)', '(ophthalmic|eye drop)') }}               then 'Ophthalmic'
        else 'Other/unknown'
    end as dosage_form
from products
