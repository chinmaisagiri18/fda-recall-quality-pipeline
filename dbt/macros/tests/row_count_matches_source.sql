{# Reconciliation test: every distinct recall in raw must reach the fact table. #}
{% test row_count_matches_source(model, column_name, source_relation) %}
with src as (select count(distinct {{ column_name }}) as n from {{ source_relation }}),
     tgt as (select count(distinct {{ column_name }}) as n from {{ model }})
select src.n as source_rows, tgt.n as model_rows
from src cross join tgt
where src.n <> tgt.n
{% endtest %}
