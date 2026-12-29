import ast
from unittest import mock

from django.template import Context, Variable
from django.test import SimpleTestCase

from django_cotton.templatetags import _component
from django_cotton.templatetags._component import PreparedValue


class PreparedValueTests(SimpleTestCase):
    def test_rendered_literals_are_evaluated(self):
        for text, expected in (
            ("3", 3),
            ("-1.5", -1.5),
            ("True", True),
            ("None", None),
            ("\n[1, 2]", [1, 2]),
            ("{'a': 1}", {"a": 1}),
            ("(1, 2)", (1, 2)),
            ("'x'", "x"),
            ("b'x'", b"x"),
        ):
            with self.subTest(text=text):
                value = PreparedValue("{% if 1 %}{{ v|safe }}{% endif %}")
                self.assertEqual(value.resolve(Context({"v": text})), expected)

    def test_rendered_text_is_not_parsed_as_a_literal(self):
        value = PreparedValue("{{ v }}")

        with mock.patch.object(ast, "literal_eval", wraps=ast.literal_eval) as literal_eval:
            for text in ("Save", "/orders/1/", "#fff", "Nonesuch", ""):
                self.assertEqual(value.resolve(Context({"v": text})), text)

        literal_eval.assert_not_called()

    def test_literals_are_not_looked_up_as_variables(self):
        with mock.patch.object(_component, "Variable", wraps=Variable) as variable:
            self.assertEqual(PreparedValue("[]").resolve(Context()), [])
            self.assertEqual(PreparedValue("{'a.b': 1}").resolve(Context()), {"a.b": 1})
            self.assertEqual(PreparedValue("['{{ v }}']").resolve(Context({"v": "x"})), ["x"])

        variable.assert_not_called()
