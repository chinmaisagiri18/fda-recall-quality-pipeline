{# True when the column contains a match for the regex (cross-database). #}
{% macro regex_contains(column, pattern) -%}
    {{ return(adapter.dispatch('regex_contains', 'fda_recalls')(column, pattern)) }}
{%- endmacro %}

{% macro default__regex_contains(column, pattern) -%}
    coalesce(regexp_instr({{ column }}, '{{ pattern }}') > 0, false)
{%- endmacro %}

{% macro duckdb__regex_contains(column, pattern) -%}
    coalesce(regexp_matches({{ column }}, '{{ pattern }}'), false)
{%- endmacro %}
