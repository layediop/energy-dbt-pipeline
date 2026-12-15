{# Convertit un horodatage UTC en heure de Paris.
   La syntaxe diffère selon le moteur : on utilise le "dispatch" de dbt. #}
{% macro to_paris_time(column) -%}
    {{ return(adapter.dispatch('to_paris_time')(column)) }}
{%- endmacro %}

{% macro default__to_paris_time(column) -%}
    from_utc_timestamp({{ column }}, 'Europe/Paris')
{%- endmacro %}

{% macro duckdb__to_paris_time(column) -%}
    timezone('Europe/Paris', {{ column }})
{%- endmacro %}
