{# Firm names vary ("Pfizer Inc.", "PFIZER, INC"). Upper-case, drop punctuation
   and common legal suffixes, collapse spaces, so one firm maps to one dimension row. #}
{% macro normalize_firm_name(column) -%}
    trim({{ regex_replace_all(
        regex_replace_all(
            regex_replace_all('upper(' ~ column ~ ')', '[^A-Z0-9 ]', ' '),
            ' (INC|INCORPORATED|LLC|L L C|LTD|LIMITED|CORP|CORPORATION|CO|COMPANY|PLC|LP)( |$)', ' '),
        ' +', ' ') }})
{%- endmacro %}

{% macro regex_replace_all(expr, pattern, replacement) -%}
    {{ return(adapter.dispatch('regex_replace_all', 'fda_recalls')(expr, pattern, replacement)) }}
{%- endmacro %}

{# Snowflake regexp_replace replaces every match by default. #}
{% macro default__regex_replace_all(expr, pattern, replacement) -%}
    regexp_replace({{ expr }}, '{{ pattern }}', '{{ replacement }}')
{%- endmacro %}

{% macro duckdb__regex_replace_all(expr, pattern, replacement) -%}
    regexp_replace({{ expr }}, '{{ pattern }}', '{{ replacement }}', 'g')
{%- endmacro %}
