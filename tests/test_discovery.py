"""Public crawler files must agree with the rendered pages and the pinned contract."""
import html
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import urlsplit
from xml.etree import ElementTree

from test_examples import build, CORE, configure_core
from test_export import export


@unittest.skipUnless((CORE / '.git').exists(), 'a core checkout is required')
class Discovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temp.cleanup)
        cls.root = Path(temp.name) / 'site'
        configure_core()
        with patch.object(build, 'OUT', cls.root):
            build.build()
        cls.home = (cls.root / 'index.html').read_text(encoding='utf-8')

    def test_sitemap_matches_every_canonical_and_share_url(self):
        tree = ElementTree.parse(self.root / 'sitemap.xml')
        urls = [e.text for e in tree.iter('{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        self.assertEqual(len(urls), len(set(urls)))
        targets = {'https://llmserde.org/apt/'}
        for path in self.root.rglob('*.html'):
            dest = path.relative_to(self.root).as_posix()
            url = 'https://llmserde.org/' + ('' if dest == 'index.html' else dest)
            targets.add(url)
            head = path.read_text(encoding='utf-8').split('</head>')[0]
            self.assertEqual(re.findall(r'<link rel="canonical" href="([^"]+)"', head), [url])
            self.assertEqual(re.findall(r'<meta property="og:url" content="([^"]+)"', head), [url])
            self.assertNotIn('noindex', head.lower())
        self.assertEqual(set(urls), targets)

    def test_public_crawler_rules_and_indexnow(self):
        rules = (self.root / 'robots.txt').read_text(encoding='utf-8')
        for bot in ('*', 'Googlebot', 'Bingbot', 'OAI-SearchBot', 'ClaudeBot', 'PerplexityBot'):
            self.assertIn(f'User-agent: {bot}\nAllow: /\n', rules)
        self.assertNotIn('Disallow:', rules)
        self.assertIn('Sitemap: https://llmserde.org/sitemap.xml\n', rules)
        self.assertRegex(build.INDEXNOW_KEY, r'^[0-9a-f]{32}$')
        self.assertEqual((self.root / f'{build.INDEXNOW_KEY}.txt').read_bytes(),
                         build.INDEXNOW_KEY.encode('ascii'))

    def test_search_metadata_is_specific_and_navigation_uses_the_canonical_home(self):
        self.assertEqual(set(build.PAGE_METADATA), set(build.PAGES.values()))
        titles, descriptions = set(), set()
        for path in self.root.rglob('*.html'):
            with self.subTest(page=path.name):
                page = path.read_text(encoding='utf-8')
                title, = re.findall(r'<title>(.*?)</title>', page)
                description, = re.findall(r'<meta name="description" content="([^"]+)">', page)
                self.assertEqual(title.count('LLMSerde'), 1)
                self.assertNotIn(title, titles)
                self.assertNotIn(description, descriptions)
                self.assertNotIn("Explore LLMSerde's application-owned", html.unescape(description))
                titles.add(title)
                descriptions.add(description)
                for prefix in ('property="og:', 'name="twitter:'):
                    self.assertIn(f'{prefix}title" content="{title}"', page)
                    self.assertIn(f'{prefix}description" content="{description}"', page)
                prefix = '' if path.parent == self.root else '../'
                home = prefix or './'
                self.assertIn(f'class="brand" href="{home}"', page)
                self.assertRegex(page, rf'<a href="{re.escape(home)}"(?: aria-current="page")?>Home</a>')
                self.assertNotIn(f'href="{prefix}index.html"', page)
        self.assertRegex(self.home, r'<title>LLMSerde[^<]+JSON[^<]+Rust, Python and Node.js</title>')

    def test_static_homepage_and_project_entity(self):
        head, body = self.home.split('</head>')
        self.assertIn('<h1', body)
        self.assertIn('<pre', body)
        self.assertIn('data-case="competing_actions"', body)
        self.assertIn('<details><summary>View the full acceptance report</summary><pre class="raw-envelope"', body)
        blocks = re.findall(r'<script type="application/ld\+json">(.*?)</script>', head, re.S)
        data, website = map(json.loads, blocks)
        self.assertEqual(website, {'@context': 'https://schema.org', '@type': 'WebSite',
                                   'name': 'LLMSerde', 'url': 'https://llmserde.org/'})
        self.assertEqual(data['@context'], 'https://schema.org')
        self.assertEqual(data['@type'], 'SoftwareSourceCode')
        self.assertEqual(data['name'], 'LLMSerde')
        self.assertEqual(data['url'], 'https://llmserde.org')
        self.assertEqual(data['codeRepository'], 'https://github.com/llmserde/llmserde')
        self.assertEqual(data['programmingLanguage'], ['Rust', 'Python', 'TypeScript'])
        self.assertEqual(set(data['license']), {'https://llmserde.org/LICENSE-MIT',
                                                'https://llmserde.org/LICENSE-APACHE'})
        self.assertTrue({data['codeRepository'], 'https://crates.io/crates/llmserde',
                         'https://pypi.org/project/llmserde/', 'https://www.npmjs.com/package/llmserde'}
                        <= set(data['sameAs']))
        self.assertEqual(data['description'], build.DESCRIPTION)
        self.assertIn(f'<meta name="description" content="{build.DESCRIPTION}">', head)

    def test_markdown_summary_and_full_guide_link_to_real_quickstarts(self):
        _, _, version = build.contract_data()
        for filename in ('llms.txt', 'llms-full.txt'):
            text = (self.root / filename).read_text(encoding='utf-8')
            self.assertTrue(text.startswith(f'# LLMSerde\n\n> {build.DESCRIPTION}\n'))
            self.assertNotRegex(text, r'<[^>]+>')
            for term in (version, 'llmserde_typed', 'llmserde-typed', 'llmserde-providers',
                         'llmserde-client', 'BAML', 'Instructor', 'json_repair'):
                self.assertIn(term, text)
            links = re.findall(r'\]\(([^)]+)\)', text)
            for url in links:
                parts = urlsplit(url)
                self.assertEqual(parts.scheme, 'https', url)
                if parts.netloc != 'llmserde.org':
                    continue
                page = self.root / (parts.path.lstrip('/') or 'index.html')
                self.assertTrue(page.is_file(), url)
                if parts.fragment:
                    self.assertIn(parts.fragment, build.Links(page.read_text(encoding='utf-8')).ids, url)

    def test_export_requires_discovery_files_only_for_new_builds(self):
        value = json.loads((self.root / 'build-manifest.json').read_text(encoding='utf-8'))
        # A local worktree can be dirty. Test the file allowlist independently.
        value['source_dirty'] = False
        export.manifest(json.dumps(value))
        for filename in ('llms.txt', 'llms-full.txt', f'{build.INDEXNOW_KEY}.txt'):
            del value['files'][filename]
            with self.assertRaisesRegex(ValueError, 'required site files'):
                export.manifest(json.dumps(value))
        export.manifest(json.dumps(value), previous=True)
        with self.assertRaises(ValueError):
            export.safe_name('unreviewed.txt')
