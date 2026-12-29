from django.template.base import Node, TemplateSyntaxError
from django.utils.safestring import mark_safe

from django_cotton.compiler_regex import Tag
from django_cotton.utils import get_cotton_data

# `&` is left alone, it belongs to what is escaped already
_ESCAPES = str.maketrans({"<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#x27;"})


def cotton_attrs(parser, token):
    nodelist = parser.parse(("endcotton:attrs",))
    parser.delete_first_token()
    return CottonAttrsNode(nodelist)


class CottonAttrsNode(Node):
    """Template code written between a component's attributes.

    `<c-button {% if busy %}disabled{% endif %} />` compiles to this tag. Its
    content is rendered like any other template code and the result is read as
    attributes of the component it sits in.
    """

    def __init__(self, nodelist):
        self.nodelist = nodelist

    def render(self, context):
        cotton_data = get_cotton_data(context)
        if not cotton_data["stack"]:
            raise TemplateSyntaxError("cotton:attrs tag must be used inside a component")
        attrs = cotton_data["stack"][-1]["attrs"]
        # The output is only split into names and values. Resolving or compiling
        # it again would run whatever a variable in it happened to contain.
        for match in Tag.attr_pattern.finditer(self.nodelist.render(context)):
            key, _quote, value, unquoted_value = match.groups()
            if key.startswith("::"):
                key = key[1:]  # as on the component tag
            if value is None and unquoted_value is None:
                attrs[key] = True
            else:
                # What is safe between attributes is not yet safe as text: `{{ attrs }}`
                # prints `title="<b>"`, and the component may print `{{ title }}`.
                value = unquoted_value if value is None else value
                attrs[key] = mark_safe(value.translate(_ESCAPES))
        return ""
