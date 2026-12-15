{# Utilise directement le nom de schéma configuré (silver, gold, ref)
   au lieu de le préfixer par le schéma de la cible. #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {%- if custom_schema_name is none -%}{{ target.schema }}{%- else -%}{{ custom_schema_name | trim }}{%- endif -%}
{%- endmacro %}
