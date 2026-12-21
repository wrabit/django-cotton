import re
from typing import List, Optional, Sequence, Set, Tuple


class Tag:
    # Every attribute has to match in exactly one way, or a tag that never closes
    # takes twice as long to reject with each attribute it has. So a value is
    # unquoted only if it does not start with a complete quoted one, and what may
    # follow a closing quote without a space, as in `a="1"{% else %}b="2"`, is
    # taken one character or one quoted value at a time.
    _key = r"[^\s/>\"'=<>`]+"
    _quoted = r"(?:\"[^\"]*\"|'[^']*')"
    _unquoted = rf"(?!{_quoted})\S+"
    _glued = rf"(?=[^\s>])(?:[^\s/>=]|/(?!\s*>)|\s*=\s*{_quoted}|=(?!\s*{_quoted}))*"
    tag_pattern = re.compile(
        rf"<(/?)c-([^\s/>]+)((?:\s+{_key}(?:\s*=\s*(?:{_quoted}(?:{_glued})?|{_unquoted}))?)*)"
        r"\s*(?:(/)\s*)?>",
        re.DOTALL,
    )
    attr_pattern = re.compile(r'([^\s/>\"\'=<>`]+)(?:\s*=\s*(?:(["\'])(.*?)\2|(\S+)))?', re.DOTALL)
    placeholder_pattern = re.compile(r"__COTTON_IGNORE_(\d+)__")
    template_tag_pattern = re.compile(r"{%\s*(\w+)")

    def __init__(self, match: re.Match, ignorables: Sequence[Tuple[str, str]] = ()):
        self.ignorables = ignorables
        self.html = match.group(0)
        self.tag_name = f"c-{match.group(2)}"
        self.attrs = match.group(3) or ""
        self.is_closing = bool(match.group(1))
        self.is_self_closing = bool(match.group(4))

    def get_template_tag(self) -> str:
        """Convert a cotton tag to a Django template tag"""
        if self.tag_name == "c-vars":
            return ""  # c-vars tags will be handled separately
        elif self.tag_name == "c-slot":
            return self._process_slot()
        elif self.tag_name == "c-portal":
            return self._process_portal()
        elif self.tag_name.startswith("c-"):
            return self._process_component()
        else:
            return self.html

    def _attr_value(self, name: str) -> Optional[str]:
        """Return the quoted value of the attribute called exactly `name`.

        Attributes are tokenised with `attr_pattern`, so a longer name such as
        `data-name="x"` is not mistaken for `name="x"`.
        """
        for match in self.attr_pattern.finditer(self.attrs):
            key, _quote, value, _unquoted_value = match.groups()
            if key == name:
                return value
        return None

    def _has_attr(self, name: str) -> bool:
        """Return True when an attribute called exactly `name` is present."""
        return any(match.group(1) == name for match in self.attr_pattern.finditer(self.attrs))

    def _process_slot(self) -> str:
        """Convert a c-slot tag to a Django template slot tag"""
        if self.is_closing:
            return "{% endcotton:slot %}"
        slot_name = self._attr_value("name")
        if slot_name is None:
            raise ValueError(f"c-slot tag must have a name attribute: {self.html}")
        return f"{{% cotton:slot {slot_name} %}}"

    def _process_portal(self) -> str:
        """<c-portal name="x" />  -> {% cotton:portal name="x" %}
        <c-portal to="x">...</c-portal> -> {% cotton:portal to="x" %}...{% endcotton:portal %}"""
        if self.is_closing:
            return "{% endcotton:portal %}"
        to = self._attr_value("to")
        name = self._attr_value("name")
        if to is not None:
            if self.is_self_closing:
                raise ValueError(f"c-portal with to= needs content to send: {self.html}")
            multiple = " multiple" if self._has_attr("multiple") else ""
            return f'{{% cotton:portal to="{to}"{multiple} %}}'
        if name is not None:
            return f'{{% cotton:portal name="{name}" %}}'
        raise ValueError(f'c-portal needs either name="..." or to="...": {self.html}')

    def _process_component(self) -> str:
        """Convert a c- component tag to a Django template component tag"""
        component_name = self.tag_name[2:]
        if self.is_closing:
            return "{% endcotton %}"
        processed_attrs, extracted_attrs = self._process_attributes()
        opening_tag = f"{{% cotton {component_name}{processed_attrs} %}}"
        if self.is_self_closing:
            return f"{opening_tag}{extracted_attrs}{{% endcotton %}}"
        return f"{opening_tag}{extracted_attrs}"

    def _template_tags(self, text: str) -> List[str]:
        """Names of the template tags written in `text`, '' for a variable."""
        names = []
        for index in self.placeholder_pattern.findall(text):
            tag = self.template_tag_pattern.match(self.ignorables[int(index)][1])
            names.append(tag.group(1) if tag else "")
        return names

    def _between_attributes(self, matches: List[re.Match]) -> Set[re.Match]:
        """The matches that are template code between the attributes, as in
        `{% if x %}disabled{% endif %}`, or stand inside of it.

        Template code in a value belongs to that value, unless it opens a block
        there which ends further on, as in `x={% if a %}1 2{% endif %}`.
        """
        outside_quotes = [m.group(1) + (m.group(4) or "") for m in matches]
        if not self.placeholder_pattern.search(" ".join(outside_quotes)):
            return set()

        tags = [self._template_tags(text) for text in outside_quotes]
        block_tags = {name[3:] for names in tags for name in names if name.startswith("end")}
        between = set()
        depth = 0
        for match, names in zip(matches, tags):
            was_open = depth > 0
            for name in names:
                if name.startswith("end"):
                    depth = max(depth - 1, 0)
                elif name in block_tags:
                    depth += 1
            if was_open or depth or self.placeholder_pattern.search(match.group(1)):
                between.add(match)
        return between

    def _process_attributes(self) -> Tuple[str, str]:
        """Process attributes - nested tag support now handles template tags"""
        processed_attrs = []
        extracted_attrs = []

        matches = list(self.attr_pattern.finditer(self.attrs))
        between = self._between_attributes(matches)

        for match in matches:
            key, quote, value, unquoted_value = match.groups()
            if match in between:
                # Left for the template engine, which renders it at render time
                extracted_attrs.append(match.group(0))
            elif value is None and unquoted_value is None:
                # Boolean attribute (no value)
                processed_attrs.append(key)
            elif value is not None:
                # Quoted value - preserve quotes
                quote_char = quote if quote else '"'
                processed_attrs.append(f'{key}={quote_char}{value}{quote_char}')
            else:
                # Unquoted value - pass through WITHOUT quotes to preserve dynamic status
                processed_attrs.append(f'{key}={unquoted_value}')

        attrs_str = " ".join(processed_attrs)
        extracted = " ".join(extracted_attrs)
        if extracted:
            extracted = f"{{% cotton:attrs %}}{extracted}{{% endcotton:attrs %}}"
        return " " + attrs_str if attrs_str else "", extracted


class CottonCompiler:
    def __init__(self):
        # Attribute values may contain `>` (`label="a > b"`, `html="<b>x</b>"`),
        # so the attribute run has to step over quoted values instead of
        # stopping at the first `>`.
        c_vars_attrs = r"""(?:[^>"']|"[^"]*"|'[^']*')*"""
        self.c_vars_pattern = re.compile(
            rf"<c-vars\s({c_vars_attrs})(?:/>|>(.*?)</c-vars>)", re.DOTALL
        )
        self.leading_load_tags_pattern = re.compile(r"^((?:\s*{%\s*load\b.*?%\}\s*)+)", re.DOTALL)
        self.ignore_pattern = re.compile(
            # Ignore Django's verbatim blocks (including named blocks)
            r"({%\s*verbatim(?:\s+\w+)?\s*%}.*?{%\s*endverbatim(?:\s+\w+)?\s*%}|"
            # cotton:verbatim isnt a real template tag, it's just a way to ignore <c-* tags from being compiled
            r"{%\s*cotton:verbatim\s*%}.*?{%\s*endcotton:verbatim\s*%}|"
            # Ignore both forms of comments
            r"{%\s*comment\s*%}.*?{%\s*endcomment\s*%}|{#.*?#}|"
            # Ignore django template tags and variables
            r"{{.*?}}|{%.*?%})",
            re.DOTALL,
        )
        self.placeholder_pattern = Tag.placeholder_pattern
        self.cotton_verbatim_pattern = re.compile(
            r"{%\s*cotton:verbatim\s*%}(.*?){%\s*endcotton:verbatim\s*%}", re.DOTALL
        )

    def exclude_ignorables(self, html: str) -> Tuple[str, List[Tuple[str, str]]]:
        ignorables = []

        def replace_ignorable(match):
            placeholder = f"__COTTON_IGNORE_{len(ignorables)}__"
            ignorables.append((placeholder, match.group(0)))
            return placeholder

        processed_html = self.ignore_pattern.sub(replace_ignorable, html)
        return processed_html, ignorables

    def restore_ignorables(self, html: str, ignorables: List[Tuple[str, str]]) -> str:
        def restore(match):
            content = ignorables[int(match.group(1))][1]
            if content.strip().startswith("{% cotton:verbatim %}"):
                # Extract content between cotton:verbatim tags, we don't want to leave these in
                verbatim = self.cotton_verbatim_pattern.search(content)
                if verbatim:
                    content = verbatim.group(1)
            return content

        # One pass: a str.replace per placeholder is quadratic on large templates
        return self.placeholder_pattern.sub(restore, html)

    def replace_tags(self, html: str, ignorables: Sequence[Tuple[str, str]] = ()) -> str:
        def replace(match):
            try:
                return Tag(match, ignorables).get_template_tag()
            except ValueError as e:
                line_number = html.count("\n", 0, match.start()) + 1
                raise ValueError(f"Error in template at line {line_number}: {str(e)}") from e

        return Tag.tag_pattern.sub(replace, html)

    def process_c_vars(self, html: str) -> Tuple[str, str]:
        """
        Extract c-vars content and convert to standalone template tag.
        Raises ValueError if more than one c-vars tag is found.
        """
        # Find all matches of c-vars tags
        matches = list(self.c_vars_pattern.finditer(html))

        if len(matches) > 1:
            raise ValueError(
                "Multiple c-vars tags found in component template. Only one c-vars tag is allowed per template."
            )

        # Process single c-vars tag if present
        match = matches[0] if matches else None
        if match:
            attrs = match.group(1)
            # Create standalone cotton:vars tag (no wrapping)
            vars_content = f"{{% cotton:vars {attrs.strip()} %}}"
            html = self.c_vars_pattern.sub("", html)  # Remove c-vars tags from html
            return vars_content, html

        return "", html

    def process(self, html: str) -> str:
        """Putting it all together"""
        processed_html, ignorables = self.exclude_ignorables(html)
        vars_content, processed_html = self.process_c_vars(processed_html)
        processed_html = self.replace_tags(processed_html, ignorables)
        processed_html = self.restore_ignorables(processed_html, ignorables)
        if vars_content:
            vars_content = self.restore_ignorables(vars_content, ignorables)
            # Keep c-vars near the top, but after any leading {% load %} tags,
            # so the hoisted vars node snapshots the same explicit libraries.
            match = self.leading_load_tags_pattern.match(processed_html)
            if match:
                processed_html = (
                    f"{match.group(1)}{vars_content}{processed_html[match.end():]}"
                )
            else:
                processed_html = f"{vars_content}{processed_html}"
        return processed_html
