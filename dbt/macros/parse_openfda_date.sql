{# openFDA dates are YYYYMMDD strings. Cross-database via adapter.dispatch:
   bad values become null, and the not_null / not_in_future tests catch them. #}
{% macro parse_openfda_date(column) -%}
    {{ return(adapter.dispatch('parse_openfda_date', 'fda_recalls')(column)) }}
{%- endmacro %}

{% macro default__parse_openfda_date(column) -%}
    try_to_date({{ column }}, 'YYYYMMDD')
{%- endmacro %}

{% macro duckdb__parse_openfda_date(column) -%}
    cast(try_strptime({{ column }}, '%Y%m%d') as date)
{%- endmacro %}
