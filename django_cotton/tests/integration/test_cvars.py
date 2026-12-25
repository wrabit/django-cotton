import copy

from django.conf import settings
from django.template import TemplateSyntaxError
from django.template.loader import render_to_string

from django_cotton.tests.utils import CottonTestCase, get_rendered


class CvarTests(CottonTestCase):
    @staticmethod
    def templates_with_url_override(*, builtins=()):
        templates = copy.deepcopy(settings.TEMPLATES)
        options = templates[0].setdefault("OPTIONS", {})
        libraries = options.setdefault("libraries", {})
        libraries["hosts_override"] = "django_cotton.tests.template_libraries.url_override"
        if builtins:
            options["builtins"] = [*builtins, *options.get("builtins", [])]
        return templates

    def test_dynamic_attributes_in_cvars(self):
        self.create_template(
            "eval_attributes_in_cvars_view.html",
            """
                <c-dynamic-attributes-cvars />        
            """,
            "view/",
        )

        self.create_template(
            "cotton/dynamic_attributes_cvars.html",
            """
                <c-vars 
                    :none="None" 
                    :number="1" 
                    :boolean_true="True" 
                    :boolean_false="False" 
                    :dict="{'key': 'value'}" 
                    :list="[1, 2, 3]" 
                    :listdict="[{'key': 'value'}]" 
                    :variable="111"             
                />
                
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

    def test_attribute_names_on_cvars_containing_hyphens_are_converted_to_underscores(
        self,
    ):
        self.create_template(
            "cotton/cvar_hyphens.html",
            """
            <c-vars x-data="{}" x-init="do_something()" />
            
            <div x-data="{{ x_data }}" x-init="{{ x_init }}"></div>
            """,
        )

        self.create_template(
            "cvar_hyphens_view.html",
            """
            <c-cvar-hyphens />
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            self.assertContains(response, 'x-data="{}" x-init="do_something()"')

    def test_unprocessable_dynamic_attributes_fallback_to_cvar_defaults(self):
        self.create_template(
            "cotton/unprocessable_dynamic_attribute.html",
            """
                <c-vars color="gray" />
                
                {{ color }}
            """,
        )

        self.create_template(
            "unprocessable_dynamic_attribute_view.html",
            """
                <c-unprocessable-dynamic-attribute :color="button.color" />
            """,
            "view/",
            context={},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertTrue("gray" in response.content.decode())

    def test_empty_cvar_is_removed_from_attrs_string(self):
        self.create_template(
            "empty_cvar_view.html",
            """
                <c-empty-cvar var="im a cvar" attr="im a fallthrough" />
            """,
            "view/",
        )

        self.create_template(
            "cotton/empty_cvar.html",
            """
                <c-vars var />
                
                attr: '{{ attr }}'
                var: '{{ var }}'
                attrs: '{{ attrs }}'
            """,
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "attr: 'im a fallthrough'")
            self.assertContains(response, "var: 'im a cvar'")
            self.assertContains(response, """attrs: 'attr="im a fallthrough"'""")

    def test_attrs_do_not_contain_cvars(self):
        self.create_template(
            "cvars_test_view.html",
            """
                <c-cvars-test-component var="im a var" attr="im an attr">
                    default slot
                </c-cvars-test-component>        
            """,
            "view/",
        )

        self.create_template(
            "cotton/cvars_test_component.html",
            """
                <c-vars var="sds" prop_with_default="1" />
                
                <div>
                    {{ testy }}
                    <p>var: '{{ var }}'</p>
                    <p>attr: '{{ attr }}'</p>
                    <p>empty_var: '{{ empty_var }}'</p>
                    <p>var_with_default: '{{ var_with_default }}'</p>
                    <p>slot: '{{ slot }}'</p>
                    <p>named_slot: '{{ named_slot }}'</p>
                    <p>attrs: '{{ attrs }}'</p>
                </div>
            """,
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "attr: 'im an attr'")
            self.assertContains(response, "var: 'im a var'")
            self.assertContains(response, """attrs: 'attr="im an attr"'""")

    def test_multiline_cvar_values(self):
        self.create_template(
            "multiline_cvar_values_view.html",
            """<c-multiline-cvar-values />""",
            "view/",
        )

        self.create_template(
            "cotton/multiline_cvar_values.html",
            """
                <c-vars multiline="line1
                line2"
                 another="one" />
            """,
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertTrue(response.status_code == 200)

    def test_assigning_cvars_as_empty_strings(self):
        self.create_template(
            "empty_string_cvars_view.html",
            """<c-empty-string-cvars />""",
            "view/",
        )

        self.create_template(
            "cotton/empty_string_cvars.html",
            """
                <c-vars test="" />
                
                {% if test == "" %}got it{% endif %}
            """,
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertTrue(response.status_code == 200)
            self.assertContains(response, "got it")

    def test_class_attrs_dont_come_through_as_lists(self):
        self.create_template(
            "empty_class_attrs_view.html",
            """<c-empty-class-attrs />""",
            "view/",
        )

        self.create_template(
            "cotton/empty_class_attrs.html",
            """
                <c-vars class="" />
                
                {% if class == "" %}got it{% endif %}
            """,
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "got it")

    def test_cvars_with_hyphens_and_underscores(self):
        self.create_template(
            "cvars_hyphens_underscores_view.html",
            """<c-cvars-hyphens-underscores 
                overwrite-hyphenated="overwrite-hyphenated"  
                overwrite_underscored="overwrite_underscored"  
            />""",
            "view/",
        )

        self.create_template(
            "cotton/cvars_hyphens_underscores.html",
            """
                <c-vars 
                    default-hyphenated="default-hyphenated"
                    default_underscored="default_underscored"
                    overwrite-hyphenated=".."
                    overwrite_underscored=".."
                />
                
                default-hyphenated: {{ default_hyphenated }}
                default_underscored: {{ default_underscored }}
                overwrite-hyphenated: {{ overwrite_hyphenated }}
                overwrite_underscored: {{ overwrite_underscored }}
            """,
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "default-hyphenated: default-hyphenated")
            self.assertContains(response, "default_underscored: default_underscored")
            self.assertContains(response, "overwrite-hyphenated: overwrite-hyphenated")
            self.assertContains(response, "overwrite_underscored: overwrite_underscored")

    def test_cvars_basics(self):
        self.create_template(
            "dynamic_cvars_basics_view.html",
            """<c-cvars-basics overwrite="overwrite" real-attribute="real" />""",
            "view/",
        )

        self.create_template(
            "cotton/cvars_basics.html",
            """
                <c-vars :unprovided="False" overwrite="default" />
                
                attrs: {{ attrs }}
                overwrite: {{ overwrite }}
                real: {{ real_attribute }} 
            """,
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, 'attrs: real-attribute="real"')
            self.assertContains(response, "overwrite: overwrite")
            self.assertContains(response, "real: real")

    def test_cvars_dynamic_defaults(self):
        self.create_template(
            "dynamic_cvars_dynamic_defaults_view.html",
            """<c-dynamic-default-cvars />""",
            "view/",
        )

        self.create_template(
            "cotton/dynamic_default_cvars.html",
            """
                <c-vars :dynamic_default="False" />
                
                {% if dynamic_default is True %}not{% endif %}
                {% if dynamic_default is False %}expected{% endif %}
            """,
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertNotContains(response, "not")
            self.assertContains(response, "expected")

    def test_overwriting_cvars_dynamic_defaults(self):
        self.create_template(
            "overwriting_cvars_dynamic_defaults_view.html",
            """<c-dynamic-default-overwrite-cvars :dynamic-default="True" />""",
            "view/",
        )

        self.create_template(
            "cotton/dynamic_default_overwrite_cvars.html",
            """
                <c-vars :dynamic-default="False" />

                {% if dynamic_default is True %}expected{% endif %}
                {% if dynamic_default is False %}not{% endif %}
            """,
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "expected")
            self.assertNotContains(response, "not")

    def test_incoming_dynamic_attributes_overwrite_cvars_dynamic_attributes(self):
        self.create_template(
            "attribute_priority_view.html",
            """<c-attr-priority :dynamic="True" />""",
            "view/",
        )

        self.create_template(
            "cotton/attr_priority.html",
            """
                <c-vars :dynamic="False" />
                
                {% if dynamic is True %}expected{% endif %}
                {% if dynamic is False %}not{% endif %}
            """,
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "expected")
            self.assertNotContains(response, "not")

    def test_cvars_are_processed_when_component_rendered_using_render_to_string(self):
        self.create_template(
            "cotton/direct_render.html",
            """
            <c-vars cvar="I'm all set" />
            
            {{ cvar|safe }}
            """,
        )

        rendered = render_to_string("cotton/direct_render.html")

        self.assertTrue("I'm all set" in rendered)

    def test_cvars_template_basic_types_parsing(self):
        self.create_template(
            "cotton/cvars_template_basic_types.html",
            """
            <c-vars 
                none="None" 
                number="1" 
                boolean_true="True" 
                boolean_false="False" />
                
            {% if none == "None" %}
                I am string None
            {% endif %}
            
            {% if number == "1" %}
                I am string 1
            {% endif %}
            
            {% if boolean_true == "True" %}
                I am string True
            {% endif %}
            
            {% if boolean_false == "False" %}
                I am string False
            {% endif %}
                
            """,
        )

        rendered = render_to_string("cotton/cvars_template_basic_types.html")

        self.assertTrue("I am string None" in rendered)
        self.assertTrue("I am string 1" in rendered)
        self.assertTrue("I am string True" in rendered)
        self.assertTrue("I am string False" in rendered)

    def test_dynamic_and_non_dynamic_cvars_of_the_same_name_cascade_as_one(self):
        self.create_template(
            "cotton/cvars_cascade.html",
            """
            <c-vars :action="{'do': 'it'}" />
            
            Attrs: '{{ attrs }}' <!-- Should not contain even 'action' (the non ':' dynamic version) -->
            Action: '{{ action }}'
            """,
        )

        # View template that uses the proxy component
        self.create_template(
            "cvars_cascade_view.html",
            """
            <c-cvars-cascade action="something completely different" />
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            content = response.content.decode().strip()

            self.assertTrue("Attrs: ''" in content)
            self.assertTrue("Action: 'something completely different'" in content)

    def test_dynamic_cvars_can_be_overridden_by_named_slots(self):
        self.create_template(
            "cotton/cvars_named_slots.html",
            """
            <c-vars :action="{'do': 'it'}" />
            
            Action: '{{ action }}'
            """,
        )

        # View template that uses the proxy component
        self.create_template(
            "cvars_named_slots_view.html",
            """
            <c-cvars-named-slots>
                <c-slot name="action">overridden action</c-slot>
            </c-cvars-named-slots>
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            content = response.content.decode().strip()

            self.assertTrue("Action: 'overridden action'" in content)

    def test_cvars_default_is_overridden_by_hyphenated_named_slot(self):
        self.create_template(
            "cotton/cvars_hyphenated_slot.html",
            """
            <c-vars leading-icon="default icon" />

            Icon: '{{ leading_icon }}'
            """,
        )

        self.create_template(
            "cvars_hyphenated_slot_view.html",
            """
            <c-cvars-hyphenated-slot>
                <c-slot name="leading-icon">star</c-slot>
            </c-cvars-hyphenated-slot>
            """,
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            content = response.content.decode().strip()

            self.assertTrue("Icon: 'star'" in content)

    def test_dynamic_cvars_are_not_present_in_attrs_string(self):
        self.create_template(
            "cotton/cvars_dynamic_attrs.html",
            """
            <c-vars :disabled />

            Attrs: '{{ attrs }}'
            """,
        )

        # View template that uses the proxy component
        self.create_template(
            "cvars_dynamic_attrs_view.html",
            """
            <c-cvars-dynamic-attrs />
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            content = response.content.decode().strip()

            self.assertTrue("Attrs: ''" in content)

    def test_cvars_with_trans_tag_in_defaults(self):
        """Test that c-vars defaults can handle {% trans %} template tags for i18n"""
        self.create_template(
            "cotton/cvars_trans_tag.html",
            """
            {% load i18n %}
            <c-vars label="{% trans 'Loading' %}" />

            <span class="spinner" title="{{ label }}">{{ label }}</span>
            """,
        )

        # View template that uses the component
        self.create_template(
            "cvars_trans_tag_view.html",
            """
            <c-cvars-trans-tag />
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            # The trans tag should be evaluated and the translated text should appear
            self.assertContains(response, 'title="Loading"')
            self.assertContains(response, ">Loading<")

    def test_cvars_only_use_explicitly_loaded_libraries(self):
        self.create_template(
            "cotton/cvars_trans_unloaded.html",
            """
            <c-vars label="{% trans 'Loading' %}" />

            <span>{{ label|safe }}</span>
            """,
        )

        self.create_template(
            "cvars_trans_unloaded_view.html",
            """
            <c-cvars-trans-unloaded />
            """,
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            self.assertContains(response, "{% trans 'Loading' %}")
            self.assertNotContains(response, ">Loading<")

    def test_cvars_with_trans_tag_override(self):
        """Test that c-vars defaults with {% trans %} can be overridden"""
        self.create_template(
            "cotton/cvars_trans_override.html",
            """
            {% load i18n %}
            <c-vars label="{% trans 'Loading' %}" />

            <span class="spinner" title="{{ label }}">{{ label }}</span>
            """,
        )

        # View template that overrides the default
        self.create_template(
            "cvars_trans_override_view.html",
            """
            <c-cvars-trans-override label="Custom Label" />
            """,
            "view/",
        )

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            # The custom label should override the trans tag default
            self.assertContains(response, 'title="Custom Label"')
            self.assertContains(response, ">Custom Label<")

    def test_cvars_with_url_tag_in_defaults(self):
        """Test that c-vars defaults can handle {% url %} template tags"""
        from django.urls import path
        from django.views.generic import TemplateView

        # Create the component with url tag in c-vars default
        self.create_template(
            "cotton/cvars_url_tag.html",
            """
            <c-vars url="{% url 'test_page' %}" />

            <a href="{{ url }}" class="link">Test Link</a>
            """,
        )

        # View template that uses the component
        self.create_template(
            "cvars_url_tag_view.html",
            """
            <c-cvars-url-tag />
            """,
            "view/",
        )

        # Create a dummy template
        self.create_template(
            "test_page.html",
            """<h1>Test Page</h1>""",
        )

        # Manually register a named url pattern
        url_pattern = path(
            "test-page/", TemplateView.as_view(template_name="test_page.html"), name="test_page"
        )
        self.url_module.urlpatterns.append(url_pattern)

        # Override URLconf
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            # The url tag should be evaluated and the URL should appear in the href
            self.assertContains(response, 'href="/test-page/"')
            self.assertContains(response, 'class="link"')

    def test_registered_url_override_library_does_not_change_cvars_url_semantics(self):
        from django.urls import path
        from django.views.generic import TemplateView

        self.create_template(
            "cotton/cvars_url_override.html",
            """
            <c-vars url="{% url 'test_page' %}" />

            <a href="{{ url }}" class="link">Test Link</a>
            """,
        )

        self.create_template(
            "cvars_url_override_view.html",
            """
            <c-cvars-url-override />
            """,
            "view/",
        )

        self.create_template(
            "test_page.html",
            """<h1>Test Page</h1>""",
        )

        self.url_module.urlpatterns.append(
            path(
                "test-page/",
                TemplateView.as_view(template_name="test_page.html"),
                name="test_page",
            )
        )

        with self.settings(
            ROOT_URLCONF=self.url_conf(),
            TEMPLATES=self.templates_with_url_override(),
        ):
            response = self.client.get("/view/")

            self.assertContains(response, 'href="/test-page/"')
            self.assertNotContains(response, 'href="/override/test_page/"')

    def test_builtin_url_override_library_changes_cvars_url_semantics(self):
        self.create_template(
            "cotton/cvars_url_override_builtin.html",
            """
            <c-vars url="{% url 'test_page' %}" />

            <a href="{{ url }}" class="link">Test Link</a>
            """,
        )

        self.create_template(
            "cvars_url_override_builtin_view.html",
            """
            <c-cvars-url-override-builtin />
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

            self.assertContains(response, 'href="/override/test_page/"')

    def test_quoteless_dynamic_cvars(self):
        """Unquoted c-vars values should be treated as dynamic"""
        self.create_template(
            "cotton/quoteless_cvars.html",
            """
            <c-vars default_true=True default_none=None default_num=42 />
            {% if default_true is True %}<p>default_true is True</p>{% endif %}
            {% if default_none is None %}<p>default_none is None</p>{% endif %}
            {% if default_num == 42 %}<p>default_num is 42</p>{% endif %}
            """,
        )

        self.create_template(
            "quoteless_cvars_view.html",
            "<c-quoteless-cvars />",
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "default_true is True")
            self.assertContains(response, "default_none is None")
            self.assertContains(response, "default_num is 42")

    def test_quoteless_cvars_with_context_variable(self):
        """Unquoted c-vars can resolve context variables"""
        self.create_template(
            "cotton/quoteless_cvars_context.html",
            """
            <c-vars default_value=from_context />
            {% if default_value == 999 %}<p>default_value is 999</p>{% endif %}
            """,
        )

        self.create_template(
            "quoteless_cvars_context_view.html",
            "<c-quoteless-cvars-context />",
            "view/",
            context={"from_context": 999},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "default_value is 999")

    def test_quoteless_cvars_override_by_component_attrs(self):
        """Quoteless c-vars defaults can be overridden by component attrs"""
        self.create_template(
            "cotton/quoteless_cvars_override.html",
            """
            <c-vars enabled=False />
            {% if enabled is True %}<p>enabled is True</p>{% endif %}
            {% if enabled is False %}<p>enabled is False</p>{% endif %}
            """,
        )

        # Without override - should use default False
        self.create_template(
            "quoteless_cvars_default_view.html",
            "<c-quoteless-cvars-override />",
            "default/",
        )

        # With override - should use True
        self.create_template(
            "quoteless_cvars_override_view.html",
            "<c-quoteless-cvars-override enabled=True />",
            "override/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            # Test default
            response = self.client.get("/default/")
            self.assertContains(response, "enabled is False")
            self.assertNotContains(response, "enabled is True")

            # Test override
            response = self.client.get("/override/")
            self.assertContains(response, "enabled is True")
            self.assertNotContains(response, "enabled is False")

    def test_merged_class(self):
        self.create_template(
            "cotton/merged_class.html",
            """<c-vars class:merge="btn btn-primary" /><button class="{{ class }}" {{ attrs }}>{{ slot }}</button>""",
        )

        cases = [
            ("<c-merged-class>Save</c-merged-class>", 'class="btn btn-primary"'),
            (
                '<c-merged-class class="w-full">Save</c-merged-class>',
                'class="btn btn-primary w-full"',
            ),
            (
                '<c-merged-class :class="extra">Save</c-merged-class>',
                'class="btn btn-primary mt-2"',
            ),
            (
                '<c-merged-class class="{{ extra }}">Save</c-merged-class>',
                'class="btn btn-primary mt-2"',
            ),
            ('<c-merged-class :class="missing">Save</c-merged-class>', 'class="btn btn-primary"'),
        ]
        for html, expected in cases:
            with self.subTest(html=html):
                rendered = get_rendered(html, {"extra": "mt-2"})
                self.assertIn(expected, rendered)
                self.assertEqual(rendered.count("class="), 1)

    def test_merged_class_keeps_other_attrs(self):
        self.create_template(
            "cotton/merged_class_attrs.html",
            """<c-vars class:merge="btn" type="button" /><button class="{{ class }}" type="{{ type }}" {{ attrs }}></button>""",
        )

        rendered = get_rendered('<c-merged-class-attrs class="w-full" type="submit" id="save" />')
        self.assertIn('class="btn w-full"', rendered)
        self.assertIn('type="submit"', rendered)
        self.assertIn('id="save"', rendered)
        self.assertEqual(rendered.count("class="), 1)

    def test_merged_class_default_with_template_variable(self):
        self.create_template(
            "cotton/merged_class_variable.html",
            """<c-vars class:merge="btn btn-{{ size }}" /><button class="{{ class }}"></button>""",
        )

        rendered = get_rendered('<c-merged-class-variable class="w-full" />', {"size": "lg"})
        self.assertIn('class="btn btn-lg w-full"', rendered)

    def test_merged_class_escaped_once(self):
        self.create_template(
            "cotton/merged_class_escaping.html",
            """<c-vars class:merge="btn before:content-['{{ icon }}']" /><b class="{{ class }}" {{ attrs }}></b>""",
        )

        context = {"icon": "x", "extra": "after:content-['y']"}
        cases = [
            '<c-merged-class-escaping class="{{ extra }}" />',
            '<c-merged-class-escaping :class="extra" />',
            "<c-merged-class-escaping class=\"after:content-['y']\" />",
        ]
        for html in cases:
            with self.subTest(html=html):
                rendered = get_rendered(html, context)
                self.assertIn("after:content-[&#x27;y&#x27;]", rendered)
                self.assertNotIn("&amp;", rendered)

    def test_merged_class_in_attrs(self):
        self.create_template(
            "cotton/merged_class_in_attrs.html",
            """<c-vars class:merge="btn" /><span>{{ attrs.class }}</span>""",
        )

        rendered = get_rendered('<c-merged-class-in-attrs class="w-full" />')
        self.assertIn("<span>btn w-full</span>", rendered)

    def test_merged_class_without_default(self):
        self.create_template(
            "cotton/merged_class_empty.html",
            """<c-vars class:merge /><button class="{{ class }}" {{ attrs }}>x</button>""",
        )

        rendered = get_rendered('<c-merged-class-empty class="w-full" id="save" />')
        self.assertIn('class="w-full"', rendered)
        self.assertIn('id="save"', rendered)
        self.assertEqual(rendered.count("class="), 1)

    def test_merge_only_for_class(self):
        self.create_template(
            "cotton/merged_style.html",
            """<c-vars style:merge="color: red" /><div style="{{ style }}"></div>""",
        )

        with self.assertRaisesMessage(TemplateSyntaxError, "only 'class' can be merged"):
            get_rendered("<c-merged-style />")

    def test_cvars_leave_attrs_whatever_the_hyphenation(self):
        # `data-id` and `data_id` are the same variable, so declaring either keeps both out of attrs
        self.create_template(
            "cotton/hyph_snake.html", '<c-vars data_id="d" /><i {{ attrs }}>{{ data_id }}</i>'
        )
        self.create_template(
            "cotton/hyph_kebab.html", '<c-vars data-id="d" /><i {{ attrs }}>{{ data_id }}</i>'
        )
        self.create_template(
            "cotton/hyph_empty.html", "<c-vars data_id /><i {{ attrs }}>{{ data_id }}</i>"
        )
        for name in ("hyph-snake", "hyph-kebab", "hyph-empty"):
            for passed in ("data_id", "data-id"):
                with self.subTest(name=name, passed=passed):
                    rendered = get_rendered(f'<c-{name} {passed}="x" title="t" />')
                    self.assertHTMLEqual(rendered, '<i title="t">x</i>')

    def test_cvars_leave_passed_down_attrs_whatever_the_hyphenation(self):
        self.create_template(
            "cotton/hyph_pass.html", '<c-vars data_id="d" /><c-hyph-plain :attrs="attrs" />'
        )
        self.create_template("cotton/hyph_plain.html", "<i {{ attrs }}></i>")
        for passed in ("data_id", "data-id"):
            with self.subTest(passed=passed):
                rendered = get_rendered(f'<c-hyph-pass {passed}="x" title="t" />')
                self.assertHTMLEqual(rendered, '<i title="t"></i>')

    def test_cvars_skip_the_default_the_parent_passed(self):
        def boom():
            raise AssertionError("default resolved")

        self.create_template(
            "cotton/skip_static.html", '<c-vars data-id="{{ boom }}" /><i>{{ data_id }}</i>'
        )
        self.create_template(
            "cotton/skip_dynamic.html", '<c-vars :data-id="boom" /><i>{{ data_id }}</i>'
        )
        for name in ("skip-static", "skip-dynamic"):
            for passed in ("data_id", "data-id"):
                with self.subTest(name=name, passed=passed):
                    rendered = get_rendered(f'<c-{name} {passed}="x" />', {"boom": boom})
                    self.assertHTMLEqual(rendered, "<i>x</i>")
