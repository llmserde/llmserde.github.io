"""Website display rules must not expose doctest-only scaffolding."""
import importlib.util
import json
import html
from pathlib import Path
import re
import unittest

spec = importlib.util.spec_from_file_location('site_build', Path(__file__).resolve().parents[1] / 'build.py')
build = importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)
CORE = build.ROOT.parent / 'llmserde'


def configure_core():
    """Use the preview's core revision, falling back to the published site."""
    source = build.OUT / 'SOURCE.json'
    if not source.is_file():
        source = build.ROOT / 'SOURCE.json'
    return build.configure(CORE, json.loads(source.read_bytes())['source_sha'])


class Examples(unittest.TestCase):
    def test_site_rename_preserves_paths_queries_fragments_and_other_projects(self):
        old = 'https://github.com/llmserde-org/llmserde-org.github.io'
        new = 'https://github.com/llmserde/llmserde.github.io'
        for suffix in ('', '/blob/' + 'a' * 40 + '/README.md?plain=1#test'):
            self.assertEqual(build.public_project_links(old + suffix), new + suffix)
        other = 'https://github.com/llmserde-org-example/project'
        self.assertEqual(build.public_project_links(other), other)

    def test_only_rust_hidden_lines_are_removed(self):
        text = '```rust\n# fn main() {\nlet x = 1;\n# Ok::<(), Error>(())\n# }\n```\n```python\n# retain comment\n```\n# Retain heading\n'
        visible = build.visible_rust_examples(text)
        self.assertNotIn('fn main()', visible)
        self.assertNotIn('Ok::<', visible)
        self.assertIn('let x = 1;', visible)
        self.assertIn('# retain comment', visible)
        self.assertIn('# Retain heading', visible)

    def test_attributes_and_escaped_hash_are_visible(self):
        self.assertEqual(build.visible_rust_examples('```rust\n#![allow(dead_code)]\n## visible\n```'),
                         '```rust\n#![allow(dead_code)]\n# visible\n```')


@unittest.skipUnless((CORE / '.git').exists(), 'a core checkout is required to resolve documentation pages')
class Pages(unittest.TestCase):
    def setUp(self):
        self.sha = configure_core()

    def test_homepage_has_share_metadata_and_home_class(self):
        rendered = build.render('site/index.md', 'index.html')
        self.assertIn('<body class="home">', rendered)
        self.assertIn('<meta name="twitter:card" content="summary_large_image">', rendered)
        self.assertIn('<meta property="og:url" content="https://llmserde.org/">', rendered)
        self.assertIn(f'<p class="lede">{build.DESCRIPTION}</p>', rendered)

    def test_contact_methods_and_source_availability(self):
        contact = build.render('site/contact.md', 'contact.html')
        for address in ('hello@llmserde.org', 'security@llmserde.org'):
            self.assertIn(f'href="mailto:{address}">{address}</a>', contact)
        self.assertIn('The maintainer confirms', contact)
        self.assertIn(build.SOURCE_BASE + 'SECURITY.md', contact)
        self.assertNotIn('security/advisories/new', contact)
        for page in ('index', 'use', 'project', 'ecosystem'):
            rendered = build.render(f'site/{page}.md', f'{page}.html')
            self.assertIn('crates.io', rendered)
            self.assertIn('0.1.0', rendered)
            self.assertNotIn('Packages for 0.1.0 are unpublished.', rendered)
            self.assertIn('href="install.html#python"', rendered)
            self.assertIn('PyPI', rendered)
            self.assertIn('href="install.html#nodejs-and-npm"', rendered)
            self.assertIn('node.js', rendered.lower())
            self.assertNotIn('PyPI and npm publication', rendered)
            self.assertNotIn('-preparation', rendered)

    def test_published_rust_libraries_link_to_the_pinned_versions(self):
        rendered = build.render('site/ecosystem.md', 'ecosystem.html')
        for crate in ('llmserde', 'llmserde-typed', 'llmserde-jsonschema',
                      'llmserde-providers', 'llmserde-client'):
            self.assertIn(f'href="https://crates.io/crates/{crate}/0.1.0"', rendered)

    def test_site_pages_are_read_from_this_repository(self):
        """`source/` supplies the page bytes; only its core-relative identity
        is borrowed, so relative links into `../docs/` keep resolving."""
        self.assertEqual(build.read_source('site/index.md'), (build.SOURCE / 'index.md').read_bytes())
        self.assertIn('site/index.md', build.PAGES)

    def test_docs_source_links_are_pinned_to_the_core_commit(self):
        rendered = build.render('docs/ROADMAP.md', 'roadmap.html')
        self.assertIn(f'https://github.com/llmserde/llmserde/blob/{self.sha}/docs/ROADMAP.md', rendered)
        self.assertNotIn('/blob/HEAD/', rendered)

    def test_site_pages_source_links_point_at_this_repository(self):
        """The pinned core revision no longer carries a `site/` directory, so
        the four site pages' "View source" links address this repository at
        its own HEAD instead of the core commit."""
        site_sha = build.site_head()
        for source, destination in build.SITE_PAGES.items():
            with self.subTest(source=source):
                rendered = build.render(source, destination)
                name = source.rsplit('/', 1)[-1]
                self.assertIn(
                    f'https://github.com/llmserde/llmserde.github.io/blob/{site_sha}/source/{name}',
                    rendered)
                self.assertNotIn(f'https://github.com/llmserde/llmserde/blob/{self.sha}/{source}', rendered)

    def test_core_pages_come_from_git_objects_not_the_working_tree(self):
        """A file absent from the pinned tree is refused rather than read."""
        with self.assertRaises(ValueError):
            build.read_source('docs/NOT-A-DOCUMENT.md')

    def test_pre_transfer_core_text_keeps_exact_revision_and_clone_instructions(self):
        from unittest.mock import patch
        sha = '1' * 40
        old = 'https://github.com/llmserde-org/'
        source = (f'# Sample\n\n[pin]({old}llmserde-client/blob/{sha}/README.md#tools)\n\n'
                  f'[main]({old}llmserde/blob/main/docs/ROADMAP.md)\n\n'
                  f'```bash\ngit clone {old}$repo.git\n```\n')
        with patch.object(build, 'read_source', return_value=source.encode()):
            page = build.render('docs/ROADMAP.md', 'roadmap.html')
        self.assertIn(f'https://github.com/llmserde/llmserde-client/blob/{sha}/README.md#tools', page)
        self.assertIn(f'https://github.com/llmserde/llmserde/blob/{self.sha}/docs/ROADMAP.md', page)
        self.assertIn('git clone https://github.com/llmserde/$repo.git', page)
        self.assertNotIn(old, page)

    def test_core_revision_root_is_a_tree(self):
        for source, destination in build.PAGES.items():
            if b'<!-- CORE_IDENTITY -->' in build.read_source(source):
                targets = build.Links(build.render(source, destination)).links
                self.assertIn(f'https://github.com/llmserde/llmserde/tree/{self.sha}', targets)
                self.assertNotIn(build.SOURCE_BASE, targets)
                return
        self.fail('missing core source identity')

    def test_relative_documentation_links_become_local_pages(self):
        match = re.match(r'href="([^"]+)"', 'href="../docs/ROADMAP.md"')
        link = build.rewrite_link(match, 'site/index.md', 'index.html')
        self.assertEqual(link, 'href="roadmap.html"')


if __name__ == '__main__':
    unittest.main()
