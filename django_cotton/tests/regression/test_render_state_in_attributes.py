"""
Template tags in an attribute value used to render with a fresh
``render_context``. Tags that keep state there started over on every render:
``{% cycle %}`` always gave its first value and ``{% block %}`` never saw the
block of a child template.
"""

from django.template.loader import render_to_string

from django_cotton.tests.utils import CottonTestCase, get_rendered


class RenderStateInAttributesTests(CottonTestCase):
    def test_cycle_advances(self):
        self.create_template("cotton/state_row.html", "<i {{ attrs }}></i>")

        rendered = get_rendered(
            """{% for i in rows %}<c-state-row class="{% cycle 'odd' 'even' %}" />{% endfor %}""",
            {"rows": range(3)},
        )

        self.assertEqual(rendered, '<i class="odd"></i><i class="even"></i><i class="odd"></i>')

    def test_block_can_be_overridden(self):
        self.create_template("cotton/state_layout.html", "<title>{{ title }}</title>")
        self.create_template(
            "state_base.html", '<c-state-layout title="{% block title %}Site{% endblock %}" />'
        )
        self.create_template(
            "state_child.html",
            '{% extends "state_base.html" %}{% block title %}Child{% endblock %}',
        )
        self.create_template(
            "state_super.html",
            '{% extends "state_base.html" %}{% block title %}Child | {{ block.super }}{% endblock %}',
        )

        self.assertEqual(render_to_string("state_base.html"), "<title>Site</title>")
        self.assertEqual(render_to_string("state_child.html"), "<title>Child</title>")
        self.assertEqual(render_to_string("state_super.html"), "<title>Child | Site</title>")
