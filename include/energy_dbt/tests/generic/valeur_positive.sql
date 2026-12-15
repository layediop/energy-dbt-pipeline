{# Test générique : échoue si une valeur est strictement négative. #}
{% test valeur_positive(model, column_name) %}
select {{ column_name }}
from {{ model }}
where {{ column_name }} < 0
{% endtest %}
