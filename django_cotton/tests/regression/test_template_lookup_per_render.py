"""
Regression tests for how often a component template is looked up.

The lookup cache used to live in ``context.render_context``, which Django
scopes to the template being rendered. A component used inside another
component therefore went through ``get_template()`` every time its parent
rendered: once per row for anything in a list. Without the cached loader that
is a full parse each time.
"""

from unittest import mock

from django.template import Context, Template

from django_cotton.templatetags import _component
from django_cotton.tests.utils import CottonTestCase, get_compiled


class TemplateLookupPerRenderTests(CottonTestCase):
    def setUp(self):
        super().setUp()
        self.create_template("cotton/lookup_icon.html", "<i></i>")
        self.create_template("cotton/lookup_row.html", "<li><c-lookup-icon /></li>")
        self.template = Template(
            get_compiled("{% for row in rows %}<c-lookup-row />{% endfor %}")
        )

    def render(self):
        with mock.patch.object(
            _component, "get_template", wraps=_component.get_template
        ) as get_template:
            output = self.template.render(Context({"rows": range(5)}))
        return output, sorted(call.args[0] for call in get_template.call_args_list)

    def test_nested_component_is_looked_up_once_per_render(self):
        output, lookups = self.render()

        self.assertEqual(output.count("<li><i></i></li>"), 5)
        self.assertEqual(lookups, ["cotton/lookup_icon.html", "cotton/lookup_row.html"])

    def test_next_render_goes_back_to_the_loader(self):
        """The cache must not outlive a render, or an uncached loader would
        stop picking up edited files."""
        self.render()
        _, lookups = self.render()

        self.assertEqual(lookups, ["cotton/lookup_icon.html", "cotton/lookup_row.html"])
