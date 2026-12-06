{# One row per day between two dates, without a package dependency. #}
{% macro date_spine(start_date, end_date) -%}
    {{ return(adapter.dispatch('date_spine', 'fda_recalls')(start_date, end_date)) }}
{%- endmacro %}

{% macro default__date_spine(start_date, end_date) -%}
    select date_day from (
        select dateadd(day, row_number() over (order by seq4()) - 1, to_date('{{ start_date }}')) as date_day
        from table(generator(rowcount => 20000))
    ) where date_day <= {{ end_date }}
{%- endmacro %}

{% macro duckdb__date_spine(start_date, end_date) -%}
    select cast(range as date) as date_day
    from range(date '{{ start_date }}', {{ end_date }} + interval 1 day, interval 1 day)
{%- endmacro %}
