{# Generic test: a date column must not be later than today (plus a grace period). #}
{% test not_in_future(model, column_name, grace_days=1) %}
select {{ column_name }}
from {{ model }}
where {{ column_name }} > current_date + {{ grace_days }}
{% endtest %}
