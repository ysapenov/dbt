{#-
    Returns the measure columns of a model, as documented in its YAML.

    Columns are read from the dbt graph, so adding a documented measure to the
    source model automatically adds it to every aggregate that uses this macro.
    Convention: measure columns start with `prefix` (default 'ftt_').
    This is a cleaned-up version of the pattern in ../fact segmentation/.
-#}
{% macro get_measure_columns(model_name, prefix='ftt_') %}
    {%- set measures = [] -%}
    {%- if execute -%}
        {%- for node in graph.nodes.values() | selectattr("resource_type", "equalto", "model") -%}
            {%- if node.name == model_name -%}
                {%- for column in node.columns -%}
                    {%- if column.lower().startswith(prefix) -%}
                        {%- do measures.append(column) -%}
                    {%- endif -%}
                {%- endfor -%}
            {%- endif -%}
        {%- endfor -%}
    {%- endif -%}
    {{ return(measures) }}
{% endmacro %}
