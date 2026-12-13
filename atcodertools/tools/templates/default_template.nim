import sequtils
proc scanf(formatstr: cstring): cint {.header: "<stdio.h>", varargs.}
proc getchar(): char {.header: "<stdio.h>", varargs.}
proc nextInt(): int =
  if scanf("%lld",addr result) != 1:
    raise newException(IOError, "invalid integer input")
proc nextFloat(): float =
  if scanf("%lf",addr result) != 1:
    raise newException(IOError, "invalid float input")
proc nextString(): string =
  var get = false
  result = ""
  while true:
    var c = getchar()
    if int(c) > int(' '):
      get = true
      result.add(c)
    else:
      if get: break
      get = false

{% if mod %}
let MOD = {{ mod }}
{% endif %}
{% if yes_str %}
let YES = "{{ yes_str }}"
{% endif %}
{% if no_str %}
let NO = "{{ no_str }}"
{% endif %}

{% if prediction_success %}
proc solve({{ formal_arguments }}):void =
  discard
{% endif %}

proc main():void =
{% if prediction_success %}
{% if multi_case %}
  {{ prefix_input_part }}
  for {{ case_loop_var }} in 0..<{{ case_count_var }}:
    {{ case_input_part | replace('\n', '\n' ~ "  ") }}
    solve({{ actual_arguments }})
{% else %}
  {{input_part}}
  solve({{ actual_arguments }})
{% endif %}
{% else %}
# Failed to predict input format
{% endif %}
  return

main()
