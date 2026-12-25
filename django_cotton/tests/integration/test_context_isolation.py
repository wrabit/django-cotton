from django.template import Context, Engine, RequestContext, engines
from django.test import RequestFactory, override_settings
from django.test.signals import template_rendered

from django_cotton.tests.utils import CottonTestCase


class ContextIsolationTests(CottonTestCase):
    def test_only_gives_isolated_context(self):
        self.create_template(
            "cotton/only.html",
            """
                <a class="{{ class|default:"donttouch" }}">test</a>
            """,
        )

        self.create_template(
            "only_view.html",
            """
            <c-only only />
            """,
            "only_view/",
            context={
                "class": "herebedragons"
            },  # this should not pass to `class` due to `only` being present
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/only_view/")
            self.assertNotContains(response, "herebedragons")
            self.assertContains(response, "donttouch")

        self.create_template(
            "only_view2.html",
            """
            <c-only class="october" only />
            """,
            "only_view2/",
            context={
                "class": "herebedragons"
            },  # this should not pass to `class` due to `only` being present
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/only_view2/")
            self.assertNotContains(response, "herebedragons")
            self.assertNotContains(response, "donttouch")
            self.assertContains(response, "october")

    def test_only_with_dynamic_components(self):
        self.create_template(
            "cotton/dynamic_only.html",
            """
            From parent comp scope: '{{ class }}'
            From view context scope: '{{ view_item }}'
            Direct attribute: '{{ direct }}'
            """,
        )

        self.create_template(
            "cotton/middle_component.html",
            """
            <c-component is="{{ comp }}" only direct="yes" />
            """,
        )

        self.create_template(
            "dynamic_only_view.html",
            """<c-middle-component class="mb-5" comp="dynamic_only" />""",
            "view/",
            context={"view_item": "blee"},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "From parent comp scope: ''")
            self.assertContains(response, "From view context scope: ''")
            self.assertContains(response, "Direct attribute: 'yes'")

    @override_settings(COTTON_ENABLE_CONTEXT_ISOLATION=False)
    def test_legacy_context_behaviour(self):
        """Test components do not have isolated context"""
        self.create_template(
            "cotton/legacy.html",
            """
            global_item: "{{ global_item }}"
            """,
        )

        self.create_template(
            "legacy_view.html",
            """<c-legacy class="mb-5" direct="yes" />""",
            "view/",
            context={"global_item": "blee"},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "blee")

    @override_settings(COTTON_ISOLATE_BY_DEFAULT=True)
    def test_smart_isolation_by_default(self):
        self.create_template(
            "cotton/receiver.html",
            """
            Global Scope: {{ global }} 
            Direct attribute: {{ direct }} 
            Custom context processor: {{ from_context_processor }}
            
            Some context from django builtins:
            request: {{ request.path }}
            user: {{ user }}
            """,
        )

        self.create_template(
            "context_isolation_view.html",
            """{% with global="leak" %}<c-receiver direct="hello" />{% endwith %}""",
            "view/",
            context={"global": "shouldnotbeseen"},
        )

        # with example_processor added and 'logo' in the context
        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")

            # Parent scope must be blocked
            self.assertNotContains(response, "Global Scope: leak")
            self.assertNotContains(response, "Global Scope: shouldnotbeseen")
            
            # Explicit attrs must work
            self.assertContains(response, "Direct attribute: hello")
            
            # Context processors MUST be preserved (Smart Isolation)
            self.assertContains(response, "Custom context processor: logo.png")
            self.assertContains(response, "request: /view/")
            self.assertContains(response, "user: AnonymousUser")

    def test_only_flag_remains_total_isolation(self):
        """Verify that 'only' flag still provides 100% total isolation (no globals)."""
        self.create_template(
            "cotton/receiver.html",
            "Request: {{ request.path }}",
        )

        self.create_template(
            "total_isolation_view.html",
            "<c-receiver only />",
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            # Global request should be MISSING in total isolation mode
            self.assertContains(response, "Request: ")
            self.assertNotContains(response, "/view/")

    @override_settings(COTTON_ISOLATE_BY_DEFAULT=True)
    def test_context_processors_fire_once_with_many_isolated_components(self):
        """Regression test for issue #269.

        When `COTTON_ISOLATE_BY_DEFAULT` is on, rendering a page with N cotton
        components must still invoke each context processor only once per
        request, not N+1 times. Earlier implementations built a fresh
        RequestContext per component, which re-triggered every processor and
        could repeatedly hit the DB for ORM-backed processors.
        """
        from example_project.context_processors import ProcessorCallCounter

        self.create_template("cotton/leaf.html", "[{{ from_context_processor }}]")
        self.create_template(
            "many_components_view.html",
            "PAGE:" + "<c-leaf />" * 10,
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            ProcessorCallCounter.count = 0
            response = self.client.get("/view/")

        # Sanity check: components actually rendered and saw processor output
        self.assertContains(response, "[logo.png]")
        # The critical assertion: processor fired exactly once for the request
        self.assertEqual(
            ProcessorCallCounter.count,
            1,
            f"Expected processor to fire exactly once, got {ProcessorCallCounter.count}. "
            "Each isolated cotton component should reuse the parent's processor output, "
            "not trigger a new RequestContext.bind_template.",
        )

    @override_settings(COTTON_ISOLATE_BY_DEFAULT=True)
    def test_context_processors_fire_once_with_nested_isolated_components(self):
        """Nested isolated components should also reuse the processor snapshot."""
        from example_project.context_processors import ProcessorCallCounter

        self.create_template("cotton/leaf.html", "[{{ from_context_processor }}]")
        self.create_template(
            "cotton/branch.html",
            "<branch>" + "<c-leaf />" * 3 + "</branch>",
        )
        self.create_template(
            "nested_view.html",
            "PAGE:" + "<c-branch />" * 3,
            "view/",
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            ProcessorCallCounter.count = 0
            response = self.client.get("/view/")

        self.assertContains(response, "[logo.png]")
        self.assertEqual(
            ProcessorCallCounter.count,
            1,
            f"Expected processor to fire exactly once, got {ProcessorCallCounter.count}. "
            "Processor snapshot must propagate through nested isolated components.",
        )

    @override_settings(COTTON_ISOLATE_BY_DEFAULT=True)
    def test_isolated_component_respects_autoescape_off(self):
        self.create_template("cotton/raw.html", "{{ value }}")
        self.create_template(
            "autoescape_view.html",
            """{% autoescape off %}<c-raw :value="markup" />{% endautoescape %}""",
            "view/",
            context={"markup": "<i>raw</i>"},
        )

        with self.settings(ROOT_URLCONF=self.url_conf()):
            response = self.client.get("/view/")
            self.assertContains(response, "<i>raw</i>")

    @override_settings(COTTON_ISOLATE_BY_DEFAULT=True)
    def test_isolated_context_inherits_what_include_only_inherits(self):
        """Django's `{% include ... only %}` is the oracle for what an isolated
        context must still inherit from its parent (request, autoescape,
        use_l10n, use_tz), so a rewrite that drops any of it fails here."""
        self.create_template("cotton/probe.html", "probe")
        self.create_template("native_probe.html", "probe")
        self.create_template(
            "probe_view.html",
            """
            {% load l10n tz %}
            {% autoescape off %}{% localize off %}{% localtime off %}
                <c-probe />
                {% include "native_probe.html" only %}
            {% endlocaltime %}{% endlocalize %}{% endautoescape %}
            """,
            "view/",
        )

        # Left out of the comparison: the variables, the render state,
        # cotton's own bookkeeping, the bound template (a component is bound
        # to its own) and the processors a RequestContext was created with.
        not_compared = {
            "dicts",
            "render_context",
            "_cotton_processor_snapshot",
            "template",
            "template_name",
            "_processors",
        }
        inherited = {}

        def record_inherited(sender, template, context, **kwargs):
            inherited[template.name] = {
                name: value for name, value in vars(context).items() if name not in not_compared
            }

        template_rendered.connect(record_inherited)
        self.addCleanup(template_rendered.disconnect, record_inherited)

        with self.settings(ROOT_URLCONF=self.url_conf()):
            self.client.get("/view/")

        self.assertEqual(inherited["cotton/probe.html"], inherited["native_probe.html"])

    @override_settings(COTTON_ISOLATE_BY_DEFAULT=True)
    def test_isolated_component_resolves_templates_with_its_own_engine(self):
        """The page may come from another engine, which can't find the
        templates the component includes."""
        self.create_template("cotton/host.html", "{% include 'part.html' %}")
        self.create_template("part.html", "part")
        other_engine = Engine(builtins=["django_cotton.templatetags.cotton"])

        page = other_engine.from_string("{% cotton host / %}")

        self.assertEqual(page.render(Context()), "part")

    @override_settings(COTTON_ISOLATE_BY_DEFAULT=True)
    def test_isolated_component_renders_from_an_unbound_request_context(self):
        """Rendering a nodelist directly skips the binding `Template.render` does."""
        self.create_template("cotton/echo.html", "{{ value }}")
        page = engines["django"].from_string("{% cotton echo value='ok' / %}").template

        output = page.nodelist.render(RequestContext(RequestFactory().get("/")))

        self.assertEqual(output, "ok")

    @override_settings(COTTON_ISOLATE_BY_DEFAULT=True)
    def test_missing_variable_log_names_the_isolated_component(self):
        self.create_template("cotton/missing.html", "{{ nope }}")
        page = engines["django"].from_string("{% cotton missing / %}")

        with self.assertLogs("django.template", "DEBUG") as logs:
            page.render()

        self.assertIn("'cotton/missing.html'", logs.records[0].getMessage())
