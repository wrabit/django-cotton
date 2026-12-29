from django.template.base import DebugLexer, Lexer
from django.test import SimpleTestCase

SOURCE = """<ul>
{% cotton row title="{{ a|default:"%}" }}" %}
  {% cotton:slot icon %}<i>
  </i>{% endcotton:slot %}
{% endcotton %}
{% cotton row
   note='it\\'s 100 %} done'
   url="{% url "x" %}" / %}
{{ last }}
</ul>"""


class TokenizerTests(SimpleTestCase):
    def test_tokens_cover_the_source_in_order(self):
        tokens = DebugLexer(SOURCE).tokenize()

        self.assertEqual("".join(SOURCE[slice(*t.position)] for t in tokens), SOURCE)

    def test_line_numbers(self):
        for lexer in (Lexer, DebugLexer):
            with self.subTest(lexer=lexer.__name__):
                tokens = lexer(SOURCE).tokenize()
                lines = {t.contents.split()[0]: t.lineno for t in tokens if t.contents.strip()}

                self.assertEqual(lines["cotton:slot"], 3)
                self.assertEqual(lines["endcotton"], 5)
                self.assertEqual(lines["cotton"], 6)
                self.assertEqual(lines["last"], 9)

    def test_cotton_tag_is_one_token(self):
        tags = [t.contents for t in Lexer(SOURCE).tokenize() if t.contents.startswith("cotton row")]

        self.assertEqual(len(tags), 2)
        self.assertTrue(tags[0].endswith('title="{{ a|default:"%}" }}"'))
        self.assertTrue(tags[1].endswith('url="{% url "x" %}" /'))
