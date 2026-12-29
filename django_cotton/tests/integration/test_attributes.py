import copy

from django.conf import settings
from django.template import Context, Template, TemplateSyntaxError

from django_cotton.tests.utils import CottonTestCase
from django_cotton.tests.utils import get_compiled


class AttributeHandlingTests(CottonTestCase):
    @staticmethod
    def templates_with_url_override(*, builtins=()):
        templates = copy.deepcopy(settings.TEMPLATES)
        options = templates[0].setdefault("OPTIONS", {})
        libraries = options.setdefault("libraries", {})
        libraries["hosts_override"] = "django_cotton.tests.template_libraries.url_override"
        if builtins:
            options["builtins"] = [*builtins, *options.get("builtins", [])]
        return templates

    def test_dynamic_attributes_on_components(self):
        self.create_template(
            "eval_attributes_on_component_view.html",
            """
                <c-dynamic-attributes-component
                        :none="None"
                        :number="1"
                        :boolean_true="True"
                        :boolean_false="False"
                        :dict="{'key': 'value'}"
                        :list="[1, 2, 3]"
                        :listdict="[{'key': 'value'}]"
                        :variable="variable"
                        :template_string_lit="{'dummy': {{ dummy }}}"
                />        
            """,
            "view/",
            context={"variable": 111, "dummy": 222},
        )

        self.create_template(
            "cotton/dynamic_attributes_component.html",
            """
                {% if none is None %}
                    <p>none is None</p>
                {% endif %}
                
                {% if number == 1 %}
                    <p>number is 1</p>
                {% endif %}
                
                {% if boolean_true is True %}
                    <p>boolean_true is True</p>
                {% endif %}
                
                {% if boolean_false is False %}
                    <p>boolean_false is False</p>
                {% endif %}
                
                {% if dict.key == 'value' %}
                    <p>dict.key is 'value'</p>
                {% endif %}
                
                {% if list.0 == 1 %}
                    <p>list.0 is 1</p>
                {% endif %}
                
                {% if listdict.0.key == 'value' %}
                    <p>listdict.0.key is 'value'</p>
                {% endif %}    
                
                {% if variable == 111 %}
                    <p>variable is 111</p>
                {% endif %}   
                
                HHH{{ template_string_lit }}HHH
                
                {% if template_string_lit.dummy == 222 %}
                    <p>template_string_lit.dummy is 222</p>
                {% endif %}            
            """,
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "none is None")
            self.assertContains(response, "number is 1")
            self.assertContains(response, "boolean_true is True")
            self.assertContains(response, "boolean_false is False")
            self.assertContains(response, "list.0 is 1")
            self.assertContains(response, "dict.key is 'value'")
            self.assertContains(response, "listdict.0.key is 'value'")
            self.assertContains(response, "variable is 111")
            self.assertContains(response, "template_string_lit.dummy is 222")

    def test_we_can_govern_whole_attributes_in_html_elements(self):
        self.create_template(
            "cotton/attribute_govern.html",
            """
            <div {% if something %} class="first" {% else %} class="second" {% endif %}><div>
            """,
        )

        self.create_template(
            "attribute_govern_view.html",
            """
            <c-attribute-govern :something="False" />
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, 'class="second"')
            self.assertNotContains(response, 'class="first"')

    def test_attribute_names_on_component_containing_hyphens_are_converted_to_underscores(
        self,
    ):
        self.create_template(
            "cotton/hyphens.html",
            """
            <div x-data="{{ x_data }}" x-init="{{ x_init }}"></div>
            """,
        )

        self.create_template(
            "hyphens_view.html",
            """
            <c-hyphens x-data="{}" x-init="do_something()" />
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            self.assertContains(response, 'x-data="{}" x-init="do_something()"')

    def test_equals_in_attribute_values(self):
        self.create_template(
            "cotton/equals.html",
            """
            <div {{ attrs }}><div>
            """,
        )

        self.create_template(
            "equals_view.html",
            """
            <c-equals
              @click="this=test"
            />
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            self.assertContains(response, '@click="this=test"')

    def test_spaces_are_maintained_around_expressions_inside_attributes(self):
        self.create_template(
            "maintain_spaces_in_attributes_view.html",
            """
            <div some_attribute_{{ id }}_something="true"></div>
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            self.assertContains(response, "some_attribute__something")

    def test_attributes_without_colons_are_not_evaluated(self):
        self.create_template(
            "cotton/static_attrs.html",
            """
                {% if something == "1,234" %}
                    All good
                {% endif %}
                
                {% if something == "(1, 234)" %}
                    "1,234" was evaluated as a tuple
                {% endif %}
            """,
        )

        self.create_template(
            "static_attrs_view.html",
            """
                <c-static-attrs something="{{ something }}" />
            """,
            "view/",
            context={"something": "1,234"},
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "All good")

    def test_attribute_merging(self):
        self.create_template(
            "cotton/merges_attributes.html",
            """
            <div {{ attrs|merge:'class:form-group another-class-with:colon' }}></div>
            """,
        )

        self.create_template(
            "attribute_merging_view.html",
            """
            <c-merges-attributes class="extra-class" silica:model="test" another="test">ss</c-merges-attributes>        
            """,
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, 'class="form-group another-class-with:colon extra-class"')

    def test_attributes_can_contain_django_native_tags(self):
        self.create_template(
            "native_tags_in_attributes_view.html",
            """                                
                <c-native-tags-in-attributes
                    attr1="Hello {{ name }}"
                    attr2="{{ test|default:'none' }}"
                    attr3="{% if 1 == 1 %}cowabonga!{% endif %}"
                    attr4="{% if 1 == 2 %}cowabonga!{% else %}pizza{% endif %}"
                >
                    <c-slot name="named">test</c-slot>
                </c-native-tags-in-attributes>
            """,
            "view/",
            context={"name": "Will", "test": "world"},
        )

        self.create_template(
            "cotton/native_tags_in_attributes.html",
            """
                Attribute 1 says: '{{ attr1 }}'
                Attribute 2 says: '{{ attr2 }}'
                Attribute 3 says: '{{ attr3 }}'
                Attribute 4 says: '{{ attr4 }}'
                attrs tag is: '{{ attrs }}'            
            """,
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            self.assertContains(response, "Attribute 1 says: 'Hello Will'")
            self.assertContains(response, "Attribute 2 says: 'world'")
            self.assertContains(response, "Attribute 3 says: 'cowabonga!'")
            self.assertContains(response, "Attribute 4 says: 'pizza'")

            self.assertContains(
                response,
                """attrs tag is: 'attr1="Hello Will" attr2="world" attr3="cowabonga!" attr4="pizza"'""",
            )

    def test_strings_with_spaces_can_be_passed(self):
        self.create_template(
            "string_with_spaces_view.html",
            """
                <c-string-test var="string with space" attr="I have spaces">
                    <c-slot name="named_slot">
                        named_slot with spaces
                    </c-slot>
                </c-string-test>            
            """,
            "view/",
        )

        self.create_template(
            "cotton/string_test.html",
            """
                <c-vars var default_var="default var" />
                
                slot: '{{ slot }}'
                attr: '{{ attr }}'
                var: '{{ var }}'
                default_var: '{{ default_var }}'
                named_slot: '{{ named_slot }}'
                attrs: '{{ attrs }}'
            """,
        )

    def test_attribute_passing(self):
        self.create_template(
            "attribute_passing_view.html",
            """
                <c-attribute-passing attribute_1="hello" and-another="woo1" thirdForLuck="yes" />       
            """,
            "view/",
        )
        self.create_template("cotton/attribute_passing.html", """<div {{ attrs }}></div>""")

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(
                response, '<div attribute_1="hello" and-another="woo1" thirdForLuck="yes">'
            )

    def test_loader_preserves_duplicate_attributes(self):
        compiled = get_compiled("""<a href="#" class="test" class="test2">hello</a>""")

        self.assertEqual(
            compiled,
            """<a href="#" class="test" class="test2">hello</a>""",
        )

    def test_boolean_attributes(self):
        self.create_template(
            "cotton/boolean_attribute.html",
            """
                {% if is_hyphenated is True %}
                    is_hyphenated is True
                {% endif %}  

                {% if is_underscored is True %}
                    is_underscored is True
                {% endif %}   
                
                attrs: {{ attrs }}
            """,
        )

        self.create_template(
            "boolean_attribute_view.html",
            """
                <c-boolean-attribute is-hyphenated is_underscored  />
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "is_hyphenated is True")
            self.assertContains(response, "is_underscored is True")
            self.assertContains(response, "attrs: is-hyphenated is_underscored")

    def test_empty_strings_are_not_considered_booleans(self):
        self.create_template(
            "cotton/empty_string_attrs.html",
            """
                {% if something1 == "" %}
                    I am string
                {% endif %}
                
                {% if something2 is True %}
                    I am boolean
                {% endif %}
            """,
        )

        self.create_template(
            "empty_string_attrs_view.html",
            """
                <c-empty-string-attrs something1="" something2 />
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "I am string")
            self.assertContains(response, "I am boolean")

    def test_htmx_attribute_values_double_quote(self):
        # tests for json-like values
        self.create_template(
            "cotton/htmx2.html",
            """
            <div {{ attrs }}><div>
            """,
        )

        self.create_template(
            "htmx_view2.html",
            """
                <c-htmx2
                  hx-vals="{'id': '1'}"
                />
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "\"{'id': '1'}\"")

    def test_htmx_attribute_values_single_quote(self):
        # tests for json-like values
        self.create_template(
            "cotton/htmx.html",
            """
            <div {{ attrs }}><div>            
            """,
        )

        self.create_template(
            "htmx_view.html",
            """
            <c-htmx
              hx-vals='{"id": "1"}'
            />
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, """'{"id": "1"}'""")

    def test_htmx_vals_again(self):
        self.create_template(
            "cotton/htmx_vals.html",
            """
            <div {{ attrs }}><div>
            """,
        )

        self.create_template(
            "htmx_vals_view.html",
            """
            <c-htmx-vals
                hx-post="/root"
                hx-trigger="click"
                hx-vals='{"use_block": "page-and-paging-controls"}'
            />
            """,
            "htmx-vals-view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/htmx-vals-view/")
            self.assertContains(response, """hx-vals='{"use_block": "page-and-paging-controls"}'""")
            self.assertContains(response, 'hx-post="/root"')
            self.assertContains(response, 'hx-trigger="click"')
            self.assertNotContains(response, 'hx-vals="')
            self.assertNotContains(response, "hx-vals=`")

    def test_string_attributes_are_not_parsed_as_variables(self):
        self.create_template(
            "cotton/string_attrs.html",
            """
                {% if string_attr == "world" %}
                    This should not occur
                {% endif %}
            
                {% if string_attr == "hello" %}
                    It's hello
                {% endif %}
            """,
        )

        self.create_template(
            "string_attrs_view.html",
            """
                <c-string-attrs string_attr="hello" />
            """,
            "view/",
            context={"hello": "world"},
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "It's hello")

    def test_attributes_remain_unordered(self):
        compiled = get_compiled(
            """
                <c-dummy>
                    <c-slot name="left">
                        in named slot: <strong {% if 1 == 2 %}hidden{% endif %}></strong>
                    </c-slot>
    
                    in default slot: <strong {% if 1 == 2 %}hidden{% endif %}></strong>
                </c-dummy>  
            """
        )

        self.assertTrue(
            "in named slot: <strong {% if 1 == 2 %}hidden{% endif %}></strong>" in compiled
        )
        self.assertTrue(
            "in default slot: <strong {% if 1 == 2 %}hidden{% endif %}></strong>" in compiled
        )

    def test_colon_escaping(self):
        self.create_template(
            "cotton/colon_escaping.html",
            """
            attrs: '{{ attrs }}'
        """,
        )

        self.create_template(
            "colon_escaping_view.html",
            """
            <c-colon-escaping 
                ::string="variable" 
                :dynamic="variable" 
                ::complex-string="{'something': 1}"
                :complex-dynamic="{'something': 1}"/>
        """,
            "view/",
            context={"variable": "Ive been resolved!"},
        )
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            self.assertContains(
                response,
                """attrs: ':string="variable" dynamic="Ive been resolved!" :complex-string="{'something': 1}" complex-dynamic="{'something': 1}"'""",
            )

    def test_double_colon_attributes_evaluate_template_variables(self):
        """Test that :: attributes evaluate Django template variables in the value"""
        self.create_template(
            "cotton/alpine_component.html",
            """<c-vars condition_ok /><div {{ attrs }}>{{ slot }}</div>""",
        )

        self.create_template(
            "alpine_view.html",
            """<c-alpine-component ::class="{{ condition_ok }} ? 'bg-green' : 'bg-red'" condition_ok />""",
            "view/",
            context={"condition_ok": True},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, """:class="True ? 'bg-green' : 'bg-red'""")

    def test_double_colon_attributes_evaluate_template_variables(self):
        """Test that :: attributes evaluate Django template variables in the value"""
        self.create_template(
            "cotton/alpine_component.html",
            """<c-vars condition_ok /><div {{ attrs }}>{{ slot }}</div>""",
        )

        self.create_template(
            "alpine_view.html",
            """<c-alpine-component ::class="{{ condition_ok }} ? 'bg-green' : 'bg-red'" condition_ok />""",
            "view/",
            context={"condition_ok": True},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, """:class="True ? 'bg-green' : 'bg-red'""")

    def test_attributes_can_contain_valid_json(self):
        self.create_template(
            "cotton/json_attrs.html",
            """
                <button {{ attrs }}>{{ slot }}</button>
            """,
        )

        self.create_template(
            "json_attrs_view.html",
            """
                <c-json-attrs data-something='{"key=dd": "the value with= spaces"}' />
            """,
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            self.assertContains(response, """{"key=dd": "the value with= spaces"}""")

    def test_attributes_can_contain_url_tags(self):
        """Test that component attributes can handle {% url %} template tags - replicates sidebar link scenario"""
        from django.urls import path
        from django.views.generic import TemplateView

        # Create a sidebar link component that accepts a url attribute
        self.create_template(
            "cotton/sidebar_link.html",
            """
                <li class="menu-item">
                    <a href="{{ url }}" class="link">{{ slot }}</a>
                </li>
            """,
        )

        # Create a dummy destination template
        self.create_template(
            "test_destination.html",
            """<h1>Destination</h1>""",
        )

        # Manually register a NAMED URL pattern
        url_pattern = path(
            "destination/",
            TemplateView.as_view(template_name="test_destination.html"),
            name="test_destination",
        )
        self.url_module.urlpatterns.append(url_pattern)

        # Use the component with {% url %} tag in the attribute
        self.create_template(
            "sidebar_link_view.html",
            """
                <c-sidebar-link url="{% url 'test_destination' %}">
                    Go to Destination
                </c-sidebar-link>
            """,
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            # The url tag should be evaluated and the URL should appear in the href
            self.assertContains(response, 'href="/destination/"')
            self.assertContains(response, 'class="link"')
            self.assertContains(response, "Go to Destination")

    def test_template_tags_in_dynamic_attributes(self):
        """Test that template tags like {% trans %} work inside :attr= dynamic attributes (#348)"""
        self.create_template(
            "cotton/table_header.html",
            """
                {% load cotton %}
                <c-vars columns="" />
                <thead>
                    <tr>
                        {% for column in columns %}
                            <th>{{ column.title }}</th>
                        {% endfor %}
                    </tr>
                </thead>
            """,
        )

        self.create_template(
            "table_header_dynamic_view.html",
            """
                {% load i18n cotton %}
                <c-table-header :columns="[
                    {'title': '{% trans \"Name\" %}'},
                    {'title': '{% trans \"Status\" %}'}
                ]" />
            """,
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "<th>Name</th>")
            self.assertContains(response, "<th>Status</th>")
            self.assertNotContains(response, "{% trans")
            self.assertNotContains(response, "&quot;")

    def test_attributes_only_use_explicitly_loaded_libraries(self):
        from django.urls import path
        from django.views.generic import TemplateView

        self.create_template(
            "cotton/tag_loading_semantics.html",
            """
                <a href="{{ href }}">{{ label|safe }}</a>
            """,
        )

        self.create_template(
            "test_destination.html",
            """<h1>Destination</h1>""",
        )

        self.url_module.urlpatterns.append(
            path(
                "destination/",
                TemplateView.as_view(template_name="test_destination.html"),
                name="test_destination",
            )
        )

        self.create_template(
            "tag_loading_semantics_view.html",
            """
                <c-tag-loading-semantics
                    href="{% url 'test_destination' %}"
                    label="{% trans 'Go to Destination' %}" />
            """,
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            self.assertContains(response, 'href="/destination/"')
            self.assertContains(response, "{% trans 'Go to Destination' %}")
            self.assertNotContains(response, ">Go to Destination<")

    def test_attributes_can_use_explicitly_loaded_i18n_tags(self):
        from django.urls import path
        from django.views.generic import TemplateView

        self.create_template(
            "cotton/tag_loading_semantics_loaded.html",
            """
                <a href="{{ href }}">{{ label }}</a>
            """,
        )

        self.create_template(
            "test_destination.html",
            """<h1>Destination</h1>""",
        )

        self.url_module.urlpatterns.append(
            path(
                "destination/",
                TemplateView.as_view(template_name="test_destination.html"),
                name="test_destination",
            )
        )

        self.create_template(
            "tag_loading_semantics_loaded_view.html",
            """
                {% load i18n %}
                <c-tag-loading-semantics-loaded
                    href="{% url 'test_destination' %}"
                    label="{% trans 'Go to Destination' %}" />
            """,
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            self.assertContains(response, 'href="/destination/"')
            self.assertContains(response, ">Go to Destination<")

    def test_registered_url_override_library_does_not_change_attr_url_semantics(self):
        from django.urls import path
        from django.views.generic import TemplateView

        self.create_template(
            "cotton/url_override_attr.html",
            """
                <a href="{{ href }}">{{ slot }}</a>
            """,
        )

        self.create_template(
            "test_destination.html",
            """<h1>Destination</h1>""",
        )

        self.url_module.urlpatterns.append(
            path(
                "destination/",
                TemplateView.as_view(template_name="test_destination.html"),
                name="test_destination",
            )
        )

        self.create_template(
            "url_override_attr_view.html",
            """
                <c-url-override-attr href="{% url 'test_destination' %}">
                    Go to Destination
                </c-url-override-attr>
            """,
            "view/",
        )

        with self.settings(
            ROOT_URLCONF=self.url_conf(),
            TEMPLATES=self.templates_with_url_override(),
        ):
            response = self.client.get("/view/")

            self.assertContains(response, 'href="/destination/"')
            self.assertNotContains(response, 'href="/override/test_destination/"')

    def test_builtin_url_override_library_changes_attr_url_semantics(self):
        self.create_template(
            "cotton/url_override_attr_builtin.html",
            """
                <a href="{{ href }}">{{ slot }}</a>
            """,
        )

        self.create_template(
            "url_override_attr_builtin_view.html",
            """
                <c-url-override-attr-builtin href="{% url 'test_destination' %}">
                    Go to Destination
                </c-url-override-attr-builtin>
            """,
            "view/",
        )

        with self.settings(
            ROOT_URLCONF=self.url_conf(),
            TEMPLATES=self.templates_with_url_override(
                builtins=("django_cotton.tests.template_libraries.url_override",)
            ),
        ):
            response = self.client.get("/view/")

            self.assertContains(response, 'href="/override/test_destination/"')

    def test_nested_quotes_in_django_filters_double_quote_outer(self):
        import datetime

        self.create_template(
            "cotton/alpine_click.html",
            """
                <button {{ attrs }}>{{ slot }}</button>
            """,
        )

        self.create_template(
            "alpine_click_view.html",
            """
                <c-alpine-click @click.stop.prevent="shownModal = 'reaction-modal-{{ event.tid }}-{{ date|date:"Y-m-d" }}'">
                    Click Me
                </c-alpine-click>
            """,
            "view/",
            context={
                "event": {"tid": "123"},
                "date": datetime.date(2024, 3, 15),
            },
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            # Verify the attribute was parsed correctly with the nested quotes
            self.assertContains(response, "shownModal = 'reaction-modal-123-2024-03-15'")
            self.assertContains(response, "Click Me")

    def test_nested_quotes_in_django_filters_single_quote_outer(self):
        import datetime

        self.create_template(
            "cotton/alpine_click2.html",
            """
                <button {{ attrs }}>{{ slot }}</button>
            """,
        )

        self.create_template(
            "alpine_click2_view.html",
            """
                <c-alpine-click2 @click.stop.prevent='shownModal = "reaction-modal-{{ event.tid }}-{{ date|date:\'Y-m-d\' }}"'>
                    Click Me
                </c-alpine-click2>
            """,
            "view/",
            context={
                "event": {"tid": "456"},
                "date": datetime.date(2024, 6, 20),
            },
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            # Verify the attribute was parsed correctly with the nested quotes
            self.assertContains(response, 'shownModal = "reaction-modal-456-2024-06-20"')
            self.assertContains(response, "Click Me")

    def test_multiple_nested_template_tags_in_attribute(self):
        self.create_template(
            "cotton/multi_nested.html",
            """
                <div {{ attrs }}></div>
            """,
        )

        self.create_template(
            "multi_nested_view.html",
            """
                <c-multi-nested
                    x-data="{ name: '{{ user.name|default:"Anonymous" }}', count: {{ count|default:"0" }} }"
                    @click="alert('User: {{ user.name|default:"Guest" }}, Count: {{ count }}')">
                </c-multi-nested>
            """,
            "view/",
            context={
                "user": {"name": "John"},
                "count": 42,
            },
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            # Verify both attributes were parsed with nested quotes intact
            self.assertContains(response, "name: 'John'")
            self.assertContains(response, "count: 42")
            self.assertContains(response, "User: John")

    def test_html_syntax_with_same_quote_type_nested_compilation(self):
        from django_cotton.tests.utils import get_compiled

        compiled = get_compiled(
            '<c-test_comp title="{% translate "Profile" %}" />'
        )

        self.assertIn("{% translate", compiled)
        self.assertIn("Profile", compiled)

    def test_quoteless_dynamic_attributes_on_components(self):
        """Unquoted values should be treated as dynamic (like :attr="value")"""
        self.create_template(
            "cotton/quoteless_test.html",
            """
            {% if none is None %}<p>none is None</p>{% endif %}
            {% if number == 1 %}<p>number is 1</p>{% endif %}
            {% if boolean_true is True %}<p>boolean_true is True</p>{% endif %}
            {% if boolean_false is False %}<p>boolean_false is False</p>{% endif %}
            {% if variable == 111 %}<p>variable is 111</p>{% endif %}
            """,
        )

        self.create_template(
            "quoteless_view.html",
            """
            <c-quoteless-test
                none=None
                number=1
                boolean_true=True
                boolean_false=False
                variable=variable
            />
            """,
            "view/",
            context={"variable": 111},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "none is None")
            self.assertContains(response, "number is 1")
            self.assertContains(response, "boolean_true is True")
            self.assertContains(response, "boolean_false is False")
            self.assertContains(response, "variable is 111")

    def test_quoteless_fallback_to_string(self):
        """Unquoted values that can't be resolved should fall back to string"""
        self.create_template(
            "cotton/fallback_test.html",
            """{{ unknown_var }}""",
        )

        self.create_template(
            "fallback_view.html",
            '<c-fallback-test unknown_var=some_undefined_thing />',
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "some_undefined_thing")


class AttributeInjectionTests(CottonTestCase):
    def test_dynamic_attr_escapes_quotes_in_attrs_output(self):
        """Ensure dynamic attribute values with quotes are HTML-escaped in {{ attrs }} (#361)"""
        self.create_template(
            "cotton/injection_test.html",
            '<input {{ attrs }} />',
        )

        self.create_template(
            "injection_test_view.html",
            '{% load cotton %}<c-injection-test :placeholder="payload" />',
            "view/",
            context={"payload": 'x" onmouseover="alert(1)'},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            content = response.content.decode()
            # The payload must NOT break out of the placeholder attribute.
            # Unsafe output: placeholder="x" onmouseover="alert(1)"
            # Safe output:   placeholder='x" onmouseover="alert(1)'
            #            or: placeholder="x&quot; onmouseover=&quot;alert(1)"
            self.assertNotIn('placeholder="x"', content)
            # The whole payload must be contained in one attribute value
            self.assertRegex(content, r'''placeholder=["']x.+alert\(1\)["']''')

    def test_dynamic_attr_wrapped_in_double_quotes_cannot_inject(self):
        """A value that starts and ends with " is not "already quoted" if it has more quotes inside"""
        self.create_template("cotton/injection_quoted.html", "<input {{ attrs }} />")
        template = Template(get_compiled('<c-injection-quoted :placeholder="payload" />'))

        cases = {
            '"x" onmouseover="alert(1)"': """<input placeholder='"x" onmouseover="alert(1)"' />""",
            '"': """<input placeholder='"' />""",
            '"x"': '<input placeholder="x" />',
        }
        for payload, expected in cases.items():
            with self.subTest(payload=payload):
                html = template.render(Context({"payload": payload})).strip()
                self.assertEqual(html, expected)

    def test_false_and_none_are_dropped_from_attrs(self):
        self.create_template(
            "cotton/bool_attrs.html",
            """<input {{ attrs }} />""",
        )

        self.create_template(
            "bool_attrs_view.html",
            """
                <c-bool-attrs name="a" :required="True" :disabled="False" :checked="is_checked" :readonly="None" />
                <c-bool-attrs name="b" :attrs="{'required': False, 'disabled': True, 'size': 0}" />
                <c-bool-attrs name="c" :hidden="'until-found'" :data-id="None" :title="missing_var" aria-pressed="false" />
            """,
            "view/",
            context={"is_checked": True},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, '<input name="a" required checked />')
            self.assertContains(response, '<input name="b" disabled size="0" />')
            self.assertContains(response, '<input name="c" hidden="until-found" aria-pressed="false" />')

    def test_short_attribute_syntax_binds_same_named_variable(self):
        self.create_template(
            "cotton/short_attr.html",
            """<input {{ attrs }} />[required={{ required }}][data_id={{ data_id }}]""",
        )

        self.create_template(
            "short_attr_view.html",
            """<c-short-attr name="a" :required :data-id />""",
            "view/",
            context={"required": True, "data_id": 7},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, '<input name="a" required data-id="7" />')
            self.assertContains(response, "[required=True][data_id=7]")

    def test_short_attribute_syntax_with_missing_variable_is_left_out(self):
        self.create_template(
            "cotton/short_attr_missing.html",
            """<input {{ attrs }} />[{{ required|default:"unset" }}]""",
        )

        self.create_template(
            "short_attr_missing_view.html",
            """<c-short-attr-missing name="a" :required />""",
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, '<input name="a" />[unset]')

    def test_bare_double_colon_prints_a_bare_single_colon_attribute(self):
        self.create_template(
            "cotton/bare_escaped.html",
            """<div {{ attrs }}></div>""",
        )

        self.create_template(
            "bare_escaped_view.html",
            """<c-bare-escaped ::open />""",
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "<div :open></div>")


class TemplateTagsBetweenAttributesTests(CottonTestCase):
    def test_template_tag_between_attributes(self):
        self.create_template(
            "cotton/tag_between_attrs.html",
            """<button {{ attrs }}>{% if disabled %}off{% else %}on{% endif %}</button>""",
        )

        self.create_template(
            "tag_between_attrs_view.html",
            """
                <c-tag-between-attrs {% if busy %}disabled{% endif %} class="a" />
                <c-tag-between-attrs {% if not busy %}disabled{% endif %} class="b" />
            """,
            "view/",
            context={"busy": True},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, '<button class="a" disabled>off</button>')
            self.assertContains(response, '<button class="b">on</button>')

    def test_several_attributes_inside_a_template_tag(self):
        self.create_template(
            "cotton/attrs_in_tag.html",
            """<c-vars method="get" /><a {{ attrs }}>{{ method }} {{ slot }}</a>""",
        )

        self.create_template(
            "attrs_in_tag_view.html",
            """
                <c-attrs-in-tag
                    {% if url %}href="{{ url }}" method="post"{% else %}aria-disabled="true"{% endif %}
                >go</c-attrs-in-tag>
                <c-attrs-in-tag
                    {% if missing %}
                        href="{{ url }}"
                    {% else %}
                        aria-disabled="true"
                    {% endif %}
                >stay</c-attrs-in-tag>
            """,
            "view/",
            context={"url": "/items/"},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, '<a href="/items/">post go</a>')
            self.assertContains(response, '<a aria-disabled="true">get stay</a>')

    def test_attribute_inside_a_template_tag_matches_one_outside(self):
        self.create_template(
            "cotton/attr_parity.html",
            """<i {{ attrs }}>{{ title }}</i>""",
        )

        self.create_template(
            "attr_parity_view.html",
            """
                <c-attr-parity title="{{ title }}" />
                <c-attr-parity {% if True %}title="{{ title }}"{% endif %} />
            """,
            "view/",
            context={"title": 'Tom & "Jerry"'},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(
                response,
                '<i title="Tom &amp; &quot;Jerry&quot;">Tom &amp; &quot;Jerry&quot;</i>',
                count=2,
            )

    def test_attributes_around_a_template_tag_keep_working(self):
        self.create_template(
            "cotton/attrs_around_tag.html",
            """<p {{ attrs }}>{{ count|add:1 }} {{ leaked|default:"isolated" }}</p>""",
        )

        self.create_template(
            "attrs_around_tag_view.html",
            """<c-attrs-around-tag :count="n" {% if a %}x{% endif %} id="i" {{ extra }} only />""",
            "view/",
            context={"n": 2, "a": True, "extra": "data-y", "leaked": "leaked"},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, '<p count="2" id="i" x data-y>3 isolated</p>')

    def test_output_of_a_template_tag_between_attributes_is_not_evaluated(self):
        self.create_template(
            "cotton/attrs_not_evaluated.html",
            """<p {{ attrs }}></p>""",
        )

        self.create_template(
            "attrs_not_evaluated_view.html",
            """<c-attrs-not-evaluated {{ extra }} {% if True %}:b="secret"{% endif %} />""",
            "view/",
            context={"extra": "a={{secret}}", "secret": "s3cret"},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, '<p a="{{secret}}" :b="secret"></p>')
            self.assertNotContains(response, "s3cret")

    def render(self, source, context=None):
        self.create_template("between_attrs_view.html", source, "view/", context=context or {})
        with self.settings(ROOT_URLCONF=self.url_conf()):
            return self.client.get("/view/")

    def test_forwarded_attrs_are_escaped_when_printed_as_text(self):
        """`{{ attrs }}` is safe to print in a tag, its values are not safe as text."""
        self.create_template(
            "cotton/attrs_target.html", """<p title="{{ title }}">{{ title }}</p>"""
        )
        self.create_template("cotton/attrs_wrapper.html", """<c-attrs-target {{ attrs }} only />""")
        self.create_template(
            "cotton/attrs_wrapper_if.html",
            """<c-attrs-target {% if True %}{{ attrs }}{% endif %} only />""",
        )

        titles = {
            "<script>1</script>": "&lt;script&gt;1&lt;/script&gt;",
            'x" onclick="y': "x&quot; onclick=&quot;y",
            """x" y='z'""": "x&quot; y=&#x27;z&#x27;",
        }
        response = self.render(
            """
            {% for title in titles %}
                <c-attrs-wrapper :title="title" />
                <c-attrs-wrapper-if :title="title" />
            {% endfor %}
            """,
            {"titles": list(titles)},
        )
        for title, escaped in titles.items():
            with self.subTest(title=title):
                self.assertContains(response, f'<p title="{escaped}">{escaped}</p>', count=2)

    def test_value_inside_a_template_tag_is_escaped_once(self):
        self.create_template("cotton/attrs_escaped_once.html", """<p>{{ title }}</p>""")

        response = self.render(
            """<c-attrs-escaped-once {% if True %}title="<b>it's {{ name }}</b>"{% endif %} />""",
            {"name": "Tom & Jerry"},
        )
        self.assertContains(response, "<p>&lt;b&gt;it&#x27;s Tom &amp; Jerry&lt;/b&gt;</p>")

    def test_attributes_from_a_loop(self):
        self.create_template("cotton/attrs_loop.html", """<p {{ attrs }}>{{ data_a }}</p>""")

        response = self.render(
            """<c-attrs-loop {% for k, v in extra.items %}{{ k }}="{{ v }}"{% endfor %} />""",
            {"extra": {"data-a": "1 2", "data-b": "3"}},
        )
        self.assertContains(response, '<p data-a="1 2" data-b="3">1 2</p>')

    def test_dynamic_component_chosen_by_a_template_tag(self):
        self.create_template("cotton/chosen_a.html", """[a {{ attrs }}]""")
        self.create_template("cotton/chosen_b.html", """[b {{ attrs }}]""")

        response = self.render(
            """
            {% for x in flags %}
                <c-component {% if x %}is="chosen-a"{% else %}is="chosen-b"{% endif %} id="i" />
            {% endfor %}
            """,
            {"flags": [True, False]},
        )
        self.assertContains(response, '[a id="i"]')
        self.assertContains(response, '[b id="i"]')

    def test_template_tag_replaces_an_attribute_of_the_same_name(self):
        self.create_template("cotton/attrs_same_name.html", """<p {{ attrs }}></p>""")

        response = self.render("""
            <c-attrs-same-name class="a" {% if True %}class="b"{% endif %} id="1" />
            <c-attrs-same-name {% if True %}class="b"{% endif %} class="a" id="2" />
            <c-attrs-same-name class="a" {% if False %}class="b"{% endif %} id="3" />
            """)
        self.assertContains(response, '<p class="b" id="1"></p>')
        self.assertContains(response, '<p class="b" id="2"></p>')
        self.assertContains(response, '<p class="a" id="3"></p>')

    def test_double_colon_inside_a_template_tag_matches_one_outside(self):
        self.create_template("cotton/attrs_colon.html", """<p {{ attrs }}></p>""")

        response = self.render("""
            <c-attrs-colon ::class="x" ::open />
            <c-attrs-colon {% if True %}::class="x" ::open{% endif %} />
            """)
        self.assertContains(response, '<p :class="x" :open></p>', count=2)

    def test_comment_between_attributes_is_dropped(self):
        self.create_template("cotton/attrs_comment.html", """<p {{ attrs }}>{{ slot }}</p>""")

        response = self.render("""
            <c-attrs-comment {# a="1" #} id="i">x</c-attrs-comment>
            <c-attrs-comment {% comment %}a="1"{% endcomment %} id="i">x</c-attrs-comment>
            """)
        self.assertContains(response, '<p id="i">x</p>', count=2)

    def test_nested_components_keep_their_own_attributes(self):
        self.create_template("cotton/attrs_nested.html", """<p {{ attrs }}>{{ slot }}</p>""")

        response = self.render(
            """<c-attrs-nested {% if True %}a{% endif %}>"""
            """<c-attrs-nested {% if True %}b{% endif %} /></c-attrs-nested>"""
        )
        self.assertContains(response, "<p a><p b></p></p>")

    def test_attrs_tag_outside_a_component_is_an_error(self):
        with self.assertRaisesMessage(TemplateSyntaxError, "must be used inside a component"):
            Template("{% cotton:attrs %}a{% endcotton:attrs %}").render(Context())
