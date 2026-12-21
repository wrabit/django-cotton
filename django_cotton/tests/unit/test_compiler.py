import time
import unittest

from django_cotton.compiler_regex import CottonCompiler
from django_cotton.tests.utils import get_compiled


class CompilerUnitTests(unittest.TestCase):
    def setUp(self):
        self.compiler = CottonCompiler()

    def test_compile_cvars_tag(self):
        source = '<c-vars title="Test" />'
        result = self.compiler.process(source)
        expected = '{% cotton:vars title="Test" %}'
        self.assertEqual(result, expected)

    def test_compile_cvars_value_with_angle_bracket(self):
        """A `>` inside a quoted value must not end the tag."""
        source = '<c-vars title="a > b" />'
        result = self.compiler.process(source)
        self.assertEqual(result, '{% cotton:vars title="a > b" %}')

    def test_compile_cvars_value_with_html(self):
        source = '<c-vars html="<b>x</b>" />'
        result = self.compiler.process(source)
        self.assertEqual(result, '{% cotton:vars html="<b>x</b>" %}')

    def test_compile_cvars_value_with_self_closing_sequence(self):
        source = '<c-vars text="x /> y" />'
        result = self.compiler.process(source)
        self.assertEqual(result, '{% cotton:vars text="x /> y" %}')

    def test_compile_cvars_paired_form_with_angle_bracket(self):
        source = '<c-vars title="a > b">ignored</c-vars>'
        result = self.compiler.process(source)
        self.assertEqual(result, '{% cotton:vars title="a > b" %}')

    def test_compile_component_tag(self):
        source = '<c-test_button>Click</c-test_button>'
        result = self.compiler.process(source)
        expected = '{% cotton test_button %}Click{% endcotton %}'
        self.assertEqual(result, expected)

    def test_compile_self_closing_component(self):
        source = '<c-test_button />'
        result = self.compiler.process(source)
        expected = '{% cotton test_button %}{% endcotton %}'
        self.assertEqual(result, expected)

    def test_compile_component_with_attrs(self):
        source = '<c-test_button class="btn" :count="5">Text</c-test_button>'
        result = self.compiler.process(source)
        expected = '{% cotton test_button class="btn" :count="5" %}Text{% endcotton %}'
        self.assertEqual(result, expected)

    def test_ignore_components_in_django_comments(self):
        source = '{% comment %}<c-test_button />{% endcomment %}'
        result = self.compiler.process(source)
        self.assertEqual(result, source)

    def test_ignore_components_in_django_verbatim(self):
        source = '{% verbatim %}<c-test_button />{% endverbatim %}'
        result = self.compiler.process(source)
        self.assertEqual(result, source)

        # Test named verbatim blocks
        source_named = '{% verbatim myblock %}<c-test_button />{% endverbatim myblock %}'
        result_named = self.compiler.process(source_named)
        self.assertEqual(result_named, source_named)

    def test_ignore_components_in_template_comments(self):
        source = '{# <c-test_button /> #}'
        result = self.compiler.process(source)
        self.assertEqual(result, source)

    def test_ignore_components_in_cotton_verbatim(self):
        source = '{% cotton:verbatim %}<c-test_button />{% endcotton:verbatim %}'
        result = self.compiler.process(source)
        expected = '<c-test_button />'
        self.assertEqual(result, expected)

    def test_preserve_django_template_tags(self):
        source = '<c-test_button>{% if True %}Yes{% endif %}</c-test_button>'
        result = self.compiler.process(source)
        expected = '{% cotton test_button %}{% if True %}Yes{% endif %}{% endcotton %}'
        self.assertEqual(result, expected)

    def test_preserve_django_variables(self):
        source = '<c-test_button>{{ user.name }}</c-test_button>'
        result = self.compiler.process(source)
        expected = '{% cotton test_button %}{{ user.name }}{% endcotton %}'
        self.assertEqual(result, expected)

    def test_preserve_regular_html(self):
        source = '<div class="test"><p>Hello</p></div>'
        result = self.compiler.process(source)
        self.assertEqual(source, result)

    def test_compile_stage_ignores_django_vars_and_tags(self):
        compiled = get_compiled(
            """
            {# I'm a comment with a cotton tag <c-vars /> #}
            {% comment %}I'm a django comment with a cotton tag <c-hello />{% endcomment %}
            {{ '<c-vars />'|safe }}
            {% cotton:verbatim %}<c-ignoreme />{% endcotton:verbatim %}
        """
        )

        self.assertIn(
            "{# I'm a comment with a cotton tag <c-vars /> #}",
            compiled,
        )
        self.assertIn(
            "{% comment %}I'm a django comment with a cotton tag <c-hello />{% endcomment %}",
            compiled,
        )
        self.assertIn(
            "{{ '<c-vars />'|safe }}",
            compiled,
        )
        self.assertIn("<c-ignoreme />", compiled)
        self.assertNotIn("{% cotton:verbatim %}", compiled)

    def test_raises_error_on_duplicate_cvars(self):
        with self.assertRaises(ValueError) as cm:
            get_compiled(
                """
                <c-vars />
                <c-vars />
            """
            )

        self.assertEqual(
            str(cm.exception),
            "Multiple c-vars tags found in component template. Only one c-vars tag is allowed per template.",
        )

    def test_raises_on_slots_without_name(self):
        with self.assertRaises(ValueError) as cm:
            get_compiled(
                """
                <c-slot />
            """
            )

        self.assertIn("c-slot tag must have a name attribute:", str(cm.exception))

    def test_slot_name_ignores_similar_attribute_names(self):
        """An attribute such as `data-name` must not be read as the slot name."""
        compiled = get_compiled('<c-slot data-name="wrong" name="right">content</c-slot>')

        self.assertIn("{% cotton:slot right %}", compiled)
        self.assertNotIn("cotton:slot wrong", compiled)

    def test_slot_name_is_read_before_a_similar_attribute(self):
        compiled = get_compiled('<c-slot name="right" data-name="wrong">content</c-slot>')

        self.assertIn("{% cotton:slot right %}", compiled)

    def test_portal_target_ignores_similar_attribute_names(self):
        compiled = get_compiled('<c-portal data-to="wrong" to="right">content</c-portal>')

        self.assertIn('{% cotton:portal to="right" %}', compiled)
        self.assertNotIn('to="wrong"', compiled)

    def test_portal_name_ignores_similar_attribute_names(self):
        compiled = get_compiled('<c-portal data-name="wrong" name="right" />')

        self.assertIn('{% cotton:portal name="right" %}', compiled)
        self.assertNotIn('name="wrong"', compiled)

    def test_portal_multiple_flag_is_read(self):
        compiled = get_compiled('<c-portal to="right" multiple>content</c-portal>')

        self.assertIn('{% cotton:portal to="right" multiple %}', compiled)

    def test_unquoted_attrs_preserved_in_compilation(self):
        """Unquoted attrs should stay unquoted when HTML is compiled to template tag"""
        compiled = get_compiled('<c-test disabled=True count=5 />')
        self.assertIn('disabled=True', compiled)
        self.assertIn('count=5', compiled)
        # Should NOT wrap in quotes
        self.assertNotIn('disabled="True"', compiled)
        self.assertNotIn('count="5"', compiled)

    def test_quoted_attrs_stay_quoted_in_compilation(self):
        """Quoted attrs should stay quoted when compiled"""
        compiled = get_compiled('<c-test disabled="True" count="5" />')
        self.assertIn('disabled="True"', compiled)
        self.assertIn('count="5"', compiled)

    def test_mixed_quoted_unquoted_attrs_compilation(self):
        """Both quoted and unquoted attrs in same component should be preserved correctly"""
        compiled = get_compiled('<c-test quoted="string" unquoted=True />')
        self.assertIn('quoted="string"', compiled)
        self.assertIn('unquoted=True', compiled)
        # Make sure unquoted isn't wrapped
        self.assertNotIn('unquoted="True"', compiled)

    def test_unquoted_cvars_preserved_in_compilation(self):
        """Unquoted c-vars attrs should stay unquoted"""
        compiled = get_compiled('<c-vars enabled=True count=42 />')
        self.assertIn('enabled=True', compiled)
        self.assertIn('count=42', compiled)
        self.assertNotIn('enabled="True"', compiled)
        self.assertNotIn('count="42"', compiled)

    def test_template_tag_between_attrs_moves_into_attrs_tag(self):
        compiled = get_compiled('<c-test {% if busy %}disabled{% endif %} class="a" />')
        self.assertEqual(
            compiled,
            '{% cotton test class="a" %}{% cotton:attrs %}{% if busy %}disabled{% endif %}'
            "{% endcotton:attrs %}{% endcotton %}",
        )

    def test_template_tag_right_after_a_quoted_value(self):
        compiled = get_compiled('<c-test {% if x %}a="1"{% else %}b="2 3"{% endif %}>t</c-test>')
        self.assertEqual(
            compiled,
            '{% cotton test %}{% cotton:attrs %}{% if x %}a="1" {% else %}b="2 3" {% endif %}'
            "{% endcotton:attrs %}t{% endcotton %}",
        )

    def test_attrs_around_template_tags_stay_on_the_component(self):
        compiled = get_compiled(
            '<c-test :items="rows" {% if a %} x {% endif %} :count="n" {{ extra }} only />'
        )
        self.assertEqual(
            compiled,
            '{% cotton test :items="rows" :count="n" only %}{% cotton:attrs %}'
            "{% if a %} x {% endif %} {{ extra }}{% endcotton:attrs %}{% endcotton %}",
        )

    def test_attributes_without_a_space_between_them(self):
        self.assertEqual(
            get_compiled("""<c-test a="1"b='2'c d=3 />"""),
            """{% cotton test a="1" b='2' c d=3 %}{% endcotton %}""",
        )

    def test_template_tag_in_a_value_stays_in_the_value(self):
        source = '<c-test a={{ a }} b="{% if x %}1{% endif %}" c={% if x %}1{% endif %} />'
        self.assertEqual(
            get_compiled(source),
            '{% cotton test a={{ a }} b="{% if x %}1{% endif %}" c={% if x %}1{% endif %} %}'
            "{% endcotton %}",
        )

    def test_unquoted_value_that_opens_a_block_moves_with_the_block(self):
        """The block would be cut in half if only its tail were moved."""
        compiled = get_compiled('<c-test id="i" a={% if x %}1 b{% endif %} c />')
        self.assertEqual(
            compiled,
            '{% cotton test id="i" c %}{% cotton:attrs %}a={% if x %}1 b{% endif %}'
            "{% endcotton:attrs %}{% endcotton %}",
        )

    def test_nested_blocks_between_attributes_stay_together(self):
        compiled = get_compiled(
            '<c-test {% if x %}{% if y %}a{% endif %} b="1"{% else %}c{% endif %} d />'
        )
        self.assertEqual(
            compiled,
            '{% cotton test d %}{% cotton:attrs %}{% if x %}{% if y %}a{% endif %} b="1" '
            "{% else %}c{% endif %}{% endcotton:attrs %}{% endcotton %}",
        )

    def test_stray_characters_after_a_quoted_value_are_tolerated(self):
        for source, expected in (
            ("""<c-test a="1"" b />""", """{% cotton test a="1" b %}{% endcotton %}"""),
            ("""<c-test a="1"b"c" />""", """{% cotton test a="1" b c %}{% endcotton %}"""),
            ("""<c-test a='it's' />""", """{% cotton test a='it' s %}{% endcotton %}"""),
            ("""<c-test a="1"= b />""", """{% cotton test a="1" b %}{% endcotton %}"""),
        ):
            with self.subTest(source=source):
                self.assertEqual(get_compiled(source), expected)

    def test_self_closing_right_after_an_attribute_without_a_space(self):
        self.assertEqual(
            get_compiled('<c-test a="1"b/>'), '{% cotton test a="1" b %}{% endcotton %}'
        )
        self.assertEqual(
            get_compiled('<c-test a="1"{% if x %} b{% endif %}/>'),
            '{% cotton test a="1" %}{% cotton:attrs %}{% if x %} b{% endif %}'
            "{% endcotton:attrs %}{% endcotton %}",
        )

    def test_unclosed_tag_is_rejected_quickly(self):
        """Each attribute used to match two ways, so 24 of them took 2**24 steps."""
        for name, source in (
            ("quoted", "<c-test " + 'a="1" ' * 24),
            ("without spaces", '<c-test a="1"' + 'b="2"' * 2000),
            ("one long name", '<c-test a="1"' + "b" * 5000),
            ("whitespace", "<c-test" + " " * 40000),
        ):
            with self.subTest(name):
                start = time.perf_counter()
                self.assertEqual(get_compiled(source), source)
                self.assertLess(time.perf_counter() - start, 1)
