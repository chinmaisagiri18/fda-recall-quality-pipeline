{# Deterministic surrogate key from one or more columns (md5 of the
   pipe-joined, null-safe values). Same output on DuckDB and Snowflake. #}
{% macro surrogate_key(columns) -%}
    md5(
    {%- for col in columns %}
        coalesce(cast({{ col }} as varchar), '_null_'){% if not loop.last %} || '|' ||{% endif %}
    {%- endfor %}
    )
{%- endmacro %}
