{# Generic test: one date must not come before another on the same row
   (for example a recall cannot terminate before it started). #}
{% test date_not_before(model, column_name, other_column) %}
select *
from {{ model }}
where {{ column_name }} is not null
  and {{ other_column }} is not null
  and {{ column_name }} < {{ other_column }}
{% endtest %}
