# Attributes

Everything on a component tag is an attribute. Each one is available in the component by name, and all of them together as [`{{ attrs }}`](template-variables.md).

## Strings

A quoted value is a string. It can contain template syntax, which is rendered first, so the component still receives a string:

```html
<c-weather unit="c" />
<c-weather unit="{{ today.unit }}" icon="fa-{{ today.icon }}" />
```

## Dynamic values with `:`

A `:` prefix passes the value itself rather than a string. The value is a context variable or a Python literal:

```html
<c-weather :today="today" />
<c-chart :height="300" :animate="True" :fallback="None" />
<c-select :options="['no', 'yes', 'maybe']" />
<c-table :config="{'sortable': True, 'page_size': 20}" />
```

When the attribute and the variable share a name, leave the value off. `:required` is `:required="required"`, and a hyphenated name looks up the snake_case variable, so `:data-id` binds `data_id`:

```html
<c-input name="email" :required :placeholder />
<!-- same as :required="required" :placeholder="placeholder" -->
```

Template expressions work inside literals too, rendered before the literal is evaluated:

```html
<c-gallery :slides="['{{ image1 }}', '{{ image2 }}']" />
<c-row :highlight="{% if important %}True{% else %}False{% endif %}" />
```

## Unquoted values

A value without quotes is looked up as a variable, falling back to the literal text if there is no such variable:

```html
<c-weather unit=unit />
```

## Boolean attributes

An attribute with no value is `True`:

```html
<c-input name="email" required />
```

```html label=cotton/input.html
{% if required %}<span>*</span>{% endif %}
```

In `{{ attrs }}` it prints as the bare name, `required`.

To set one from a variable, pass it dynamically:

```html
<c-input name="email" :required="field.required" />
```

In `{{ attrs }}` a value of `False` or `None` leaves the attribute out, so `required="False"` can't slip through. When an attribute needs the literal word, as `aria-expanded` does, pass it as a string: `aria-expanded="false"`.

## Template tags between attributes

Template tags and variables can stand between the attributes, as on any HTML element:

```html
<c-button {% if busy %}disabled{% endif %} class="primary" />
<c-link {% if url %}hx-get="{{ url }}" hx-trigger="click"{% else %}aria-disabled="true"{% endif %} />
```

Whatever they render is read as plain attributes, a name or `name="value"`:

- A `:dynamic` attribute is not resolved in there, so keep those outside the tag.
- Values are text. HTML in a value is escaped, so pass markup through a [slot](c-slot.md).
- An attribute in a template tag replaces one of the same name on the component tag, whichever comes first.
- As in HTML, put quotes around a value that comes from a variable.

To hand all of a component's attributes on to another one, use `:attrs="attrs"`, described below. It keeps lists and numbers as they are, while `{{ attrs }}` turns them into text.

## Passing a dictionary with `:attrs`

`:attrs` takes a dictionary and merges its keys in alongside the other attributes. Useful when a view, or a wrapping component, already holds them:

```html
<c-input :attrs="widget_attrs" required />
```

```html label=cotton/outer.html
<c-inner :attrs="attrs">{{ slot }}</c-inner>
```

See [attribute proxying](attribute-proxying.md).

## Alpine's `:` shorthand {#alpine}

A single `:` is Cotton's dynamic prefix, so escape Alpine's `x-bind` shorthand with `::`. The attribute reaches `{{ attrs }}` with one colon:

```html
<c-button ::class="open ? 'active' : ''" />
<!-- <button :class="open ? 'active' : ''"> -->
```

## Names

Hyphenated attributes are available as snake_case variables, `data-id` becomes `{{ data_id }}`, while `{{ attrs }}` prints them as written. `only` and `is` are reserved: `only` isolates the component and `is` names a [dynamic component](component-tag.md), and neither reaches `{{ attrs }}`.
