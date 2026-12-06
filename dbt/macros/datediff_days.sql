{% macro datediff_days(start_col, end_col) -%}
    {{ return(adapter.dispatch('datediff_days', 'fda_recalls')(start_col, end_col)) }}
{%- endmacro %}

{% macro default__datediff_days(start_col, end_col) -%}
    datediff(day, {{ start_col }}, {{ end_col }})
{%- endmacro %}

{% macro duckdb__datediff_days(start_col, end_col) -%}
    date_diff('day', {{ start_col }}, {{ end_col }})
{%- endmacro %}
