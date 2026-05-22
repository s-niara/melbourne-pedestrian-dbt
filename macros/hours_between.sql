{# 
  hours_between
  =============
  Returns the number of hours between two timestamp columns.
  Used in analytics models to compute sensor coverage over a period.

  Usage:
      {{ hours_between('start_ts', 'end_ts') }}
#}

{% macro hours_between(start_ts, end_ts) %}
    date_diff('hour', {{ start_ts }}, {{ end_ts }})
{% endmacro %}
