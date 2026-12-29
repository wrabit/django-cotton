"""
Enable nested tag support for Django's template lexer to handle Cotton tags specially.

This allows template tags inside quoted attributes of {% cotton %}, {% cotton:vars %}, and {% cotton:slot %} tags to work properly.

For example:
<c-my-component label="{% trans 'Loading' %}" />
<c-vars default_text="{% blocktrans %}Hello, {{ user }}!{% endblocktrans %}" />
"""

import re

from django.template import base as template_base

# The start of a {% cotton %}, {% cotton:vars %} or {% cotton:slot %} tag
_COTTON_TAG_RE = re.compile(r"\{% ?cotton(?::vars|:slot)? ")
# What decides where such a tag ends
_DELIMITER_RE = re.compile(r"""\{\{|\}\}|\{%|%\}|["']""")


def _shift_tokens(tokens, lineno_offset, char_offset):
    """Make tokens from a sub-lexer relative to the whole template."""
    for token in tokens:
        token.lineno += lineno_offset
        # DebugLexer sets positions; the debug page needs them for the full source
        if token.position is not None:
            token.position = (token.position[0] + char_offset, token.position[1] + char_offset)


def _find_tag_end(template_string, position):
    """Return the index after the %} that closes the Cotton tag, searching from `position`.

    A %} inside a quoted value or a nested {{ }} / {% %} does not close it.
    """
    quote_char = None
    django_var_depth = 0  # Tracks {{ }} blocks
    django_tag_depth = 0  # Tracks nested {% %} blocks

    while True:
        match = _DELIMITER_RE.search(template_string, position)
        if match is None:
            return len(template_string)

        delimiter = match.group()
        position = match.end()

        if delimiter == "{{":
            django_var_depth += 1
        elif delimiter == "}}":
            django_var_depth = max(0, django_var_depth - 1)
        elif delimiter == "{%":
            django_tag_depth += 1
        elif delimiter == "%}":
            if django_tag_depth > 0:
                django_tag_depth -= 1
            elif quote_char is None:
                return position
            else:
                # Part of the quoted value; its } may still belong to a }}
                position -= 1
        # Quotes only count outside of Django template syntax
        elif django_var_depth == 0 and django_tag_depth == 0:
            if quote_char is None:
                quote_char = delimiter
            elif delimiter == quote_char and template_string[match.start() - 1] != "\\":
                quote_char = None


def _create_smart_tokenize(original_lexer_tokenize, original_debug_lexer_tokenize):
    """Create a smart tokenizer that handles {% cotton %} and {% cotton:vars %} tags specially."""

    def smart_tokenize(self):
        """
        Enhanced tokenizer that treats {% cotton %} and {% cotton:vars %} tags specially.

        For Cotton tags, we parse the entire tag as one unit,
        preserving template tags inside quoted attribute values.
        For all other content, we delegate to Django's original tokenizer.
        """
        # We check isinstance(self, DebugLexer) to respect each engine's debug setting
        if isinstance(self, template_base.DebugLexer):
            original_tokenize = original_debug_lexer_tokenize
        else:
            original_tokenize = original_lexer_tokenize

        template_string = self.template_string
        match = _COTTON_TAG_RE.search(template_string)
        if match is None:
            return original_tokenize(self)

        result = []
        position = 0
        lineno_offset = 0  # Newlines before `position`, counted along the way

        def tokenize_chunk(chunk):
            # Create same type of lexer to preserve debug behavior
            tokens = original_tokenize(self.__class__(chunk))
            _shift_tokens(tokens, lineno_offset, position)
            result.extend(tokens)

        while match is not None:
            tag_start = match.start()
            if tag_start > position:
                chunk = template_string[position:tag_start]
                tokenize_chunk(chunk)
                lineno_offset += chunk.count("\n")

            position = _find_tag_end(template_string, match.end())
            token_string = template_string[tag_start:position]
            result.append(
                self.create_token(token_string, (tag_start, position), lineno_offset + 1, True)
            )
            lineno_offset += token_string.count("\n")
            match = _COTTON_TAG_RE.search(template_string, position)

        if position < len(template_string):
            tokenize_chunk(template_string[position:])

        return result

    return smart_tokenize


def enable_nested_tag_support():
    """
    Enable nested tag support for Django's template lexer.

    Called during Django initialization in AppConfig.ready().
    Patches both Lexer and DebugLexer to handle nested tags in Cotton component attributes.
    """
    # Capture originals before patching
    original_lexer_tokenize = template_base.Lexer.tokenize
    original_debug_lexer_tokenize = template_base.DebugLexer.tokenize

    # Create and apply the smart tokenizer to both Lexer and DebugLexer
    smart_tokenize = _create_smart_tokenize(original_lexer_tokenize, original_debug_lexer_tokenize)
    template_base.Lexer.tokenize = smart_tokenize
    template_base.DebugLexer.tokenize = smart_tokenize
