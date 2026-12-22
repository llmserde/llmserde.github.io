import hashlib
import html
import json
import re
import unittest

from test_examples import build, CORE, configure_core


class ProviderBoard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (CORE / ".git").exists():
            raise unittest.SkipTest("board tests require the core checkout")
        cls.core_sha = configure_core()
        cls.page = build.render("docs/PROVIDER-COMPATIBILITY.md", "compatibility.html")
        cls.provider_sha = json.loads(build.read_source("release/manifest.json"))["siblings"]["llmserde-providers"]["sha"]

    def test_board_is_core_documentation_and_reachable_from_both_reader_routes(self):
        self.assertIn(f"/llmserde/blob/{self.core_sha}/docs/PROVIDER-COMPATIBILITY.md", self.page)
        self.assertIn(f"/llmserde-providers/blob/{self.provider_sha}/conformance/provider-registry.json", self.page)
        for name in ("implement", "ecosystem"):
            rendered = build.render(f"site/{name}.md", f"{name}.html")
            self.assertRegex(rendered, r'href="compatibility\.html(?:#wire-codecs)?"')
        self.assertNotIn("<script", self.page)
        self.assertIn('<code>not_run</code>', self.page)
        self.assertIn("The board records no", self.page)

    def test_every_pinned_surface_keeps_its_evidence_limits_and_fragment(self):
        providers = CORE.parent / "llmserde-providers"
        if not (providers / ".git").exists():
            self.skipTest("optional provider checkout for cross-repository verification")
        raw = build.git(providers, "show", f"{self.provider_sha}:conformance/provider-registry.json", binary=True)
        registry = json.loads(raw)
        self.assertIn(hashlib.sha256(raw).hexdigest(), self.page)
        sections = dict(re.findall(r'<details class="provider-entry" id="([^"]+)">(.*?)</details>', self.page, re.S))
        self.assertEqual(set(sections), {entry["id"] for entry in registry["surfaces"]})
        for entry in registry["surfaces"]:
            with self.subTest(surface=entry["id"]):
                section = sections[entry["id"]]
                self.assertIn(f'href="#{entry["id"]}"', section)
                for literal in (entry["limit"], entry["next"]):
                    self.assertIn(literal, html.unescape(section))
                for observation in entry["evidence"]:
                    self.assertIn(observation["detail"], html.unescape(section))
                if not entry["evidence"]:
                    self.assertIn("none recorded", section)
                for source in [entry["source"], *(obs["source"] for obs in entry["evidence"])]:
                    url = source if source.startswith("https://") else f"https://github.com/llmserde/llmserde-providers/blob/{self.provider_sha}/{source}"
                    url = url.replace("https://github.com/llmserde-org/", "https://github.com/llmserde/")
                    self.assertIn(f'href="{url}"', section)
        for review in registry["reviewed_declarations"].values():
            self.assertIn(review["sha256"], self.page)
            self.assertIn(f'/{review["repository"]}/blob/{review["revision"]}/{review["path"]}', self.page)

    def test_external_checks_and_local_evidence_stay_distinct(self):
        self.assertIn('id="what-still-needs-a-deployment-check"', self.page)
        self.assertIn('No API subscription is needed to contribute.', self.page)
        entries = dict(re.findall(r'<details class="provider-entry" id="([^"]+)">(.*?)</details>', self.page, re.S))
        for anchor, entry in entries.items():
            with self.subTest(anchor=anchor):
                self.assertIn("External check requested", entry)
        for anchor in ("qwen-chat", "kimi-chat"):
            self.assertIn("Loopback HTTP", entries[anchor])
        for anchor in ("deepseek-chat", "openrouter-chat", "groq-chat", "cohere-chat",
                       "xai-chat", "together-chat"):
            self.assertIn("Documented route · Offline fixture", entries[anchor])
        for anchor in ("google-generate-content", "mistral-chat", "anthropic-messages"):
            self.assertIn("Offline fixture", entries[anchor])
        self.assertIn("responseFormat.text", entries["google-generate-content"])
        self.assertIn('id="contribute-a-result"', self.page)
