"""The shared field-guide design is a local snapshot, not a sibling build input."""
import hashlib
import html
import re
import unittest
from unittest.mock import patch

from test_examples import build, CORE, configure_core


class SharedDesign(unittest.TestCase):
    def test_reviewed_openradis_styles_are_preserved_as_one_snapshot(self):
        css = (build.SOURCE / 'style.css').read_text()
        shared = css.split('/* BEGIN OPENRADIS SHARED DESIGN */\n', 1)[1].split(
            '/* END OPENRADIS SHARED DESIGN */', 1)[0]
        self.assertEqual(hashlib.sha256(shared.encode()).hexdigest(),
                         '0d9aaea5a3b51fbbac5d0d2df6e1fde9b21236aa37edc9c132b6f039768976af')
        self.assertNotIn('@import', css)
        self.assertNotIn('url(', css)
        self.assertIn('details::details-content', css)
        self.assertIn('.ownership-list>div', css)


@unittest.skipUnless((CORE / '.git').exists(), 'a core checkout is required')
class FieldGuideLayout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        configure_core()

    def test_masthead_and_navigation_are_separate_shared_components(self):
        for source, destination in build.PAGES.items():
            with self.subTest(page=destination):
                page = build.render(source, destination)
                header = re.search(r'<header class="masthead">(.*?)</header>', page, re.S)[1]
                self.assertIn('class="brand"', header)
                self.assertIn('class="edition"', header)
                self.assertNotIn('<nav', header)
                self.assertIn('</header>\n<nav class="site-nav" aria-label="Site">', page)
                self.assertIn('tabindex="-1"', page)
                self.assertNotIn('class="site-header"', page)
                self.assertNotIn('<body class="document">', page)

    def test_home_title_is_inside_the_hero_without_changing_its_anchor(self):
        source = build.read_source('site/index.md').decode()
        original = build.markdown.markdown(source, extensions=['toc'])
        heading = re.search(r'<h1\b.*?</h1>', original, re.S)[0]
        page = build.render('site/index.md', 'index.html')
        hero = re.search(r'<section class="hero".*?</section>', page, re.S)[0]
        self.assertIn(heading, hero)
        self.assertEqual(page.count('<h1'), 1)
        install = build.render('site/install.md', 'install.html')
        commands = re.findall(r'<code data-copy="[^"]+">([^<]+)</code>', hero)
        self.assertEqual(len(commands), 4)
        for command, prefix in zip(commands, ['cargo add', 'python -m pip', 'npm install', 'sudo apt']):
            self.assertTrue(command.startswith(prefix))
            self.assertIn(html.unescape(command), html.unescape(install))
        self.assertIn('Set up signed APT first', hero)
        matrix = re.search(r'<table class="surfaces">.*?</table>', page, re.S)[0]
        self.assertLess(page.index(matrix), page.index('class="routes"'))
        for label in ('Local parsing', 'Type checks', 'llmserde-providers', 'llmserde-client', 'Your runtime decoder'):
            self.assertIn(label, matrix)
        self.assertEqual(matrix.count('Use your SDK'), 2)
        self.assertIn('id="main" class="home-page"', page)
        self.assertNotIn('<!-- HERO_TITLE -->', page)

    def test_parser_demo_stays_between_install_and_language_table(self):
        page = build.render('site/index.md', 'index.html')
        demo = re.search(r'<section class="parse-demo".*?</section>', page, re.S)[0]
        self.assertLess(page.index('sudo apt install llmserde-cli'), page.index(demo))
        self.assertLess(page.index(demo), page.index('class="surfaces"'))
        self.assertIn('href="#try"', page.split('</section>', 1)[0])
        self.assertIn('id="try" aria-labelledby="try-title"', demo)
        self.assertIn('<h2 id="try-title">Did the code review find anything?</h2>', demo)
        self.assertEqual(re.findall(r'class="step-label"[^>]*>([^<]+)', demo),
                         ['01 / Raw reply', '02 / No value returned', '03 / Audit report'])
        self.assertIn('for="raw"', demo)
        self.assertRegex(demo, r'<textarea id="raw"[^>]*\breadonly\b[^>]*aria-describedby="hint"')
        self.assertIn('aria-labelledby="out-title"', demo)
        self.assertIn('id="ruling" aria-live="polite">Rejected at value_policy', demo)
        self.assertIn('<noscript>', demo)
        self.assertNotIn('<form', demo)
        self.assertIn('class="demo-act" hidden', demo)
        self.assertTrue({'sample', 'compare', 'replay', 'save', 'load', 'suite', 'export',
                         'full-json', 'results', 'outcome'} <= build.Links(demo).ids)
        self.assertEqual(page.count('<div'), page.count('</div>'))

    def test_project_links_logo_and_install_work_at_both_depths(self):
        logo = 'logo-llmserde.jpg'
        self.assertIn(logo, build.COPIED_ASSETS)
        self.assertTrue((build.SOURCE / logo).read_bytes().startswith(b'\xff\xd8'))
        for source, destination in build.PAGES.items():
            with self.subTest(page=destination):
                page = build.render(source, destination)
                header = page.split('<header class="masthead">')[1].split('</header>')[0]
                prefix = '../' if destination.startswith('rfcs/') else ''
                self.assertIn(f'src="{prefix}{logo}" alt=""', header)
                self.assertIn(f'href="{prefix}install.html"', page)
                self.assertIn(f'property="og:image" content="https://llmserde.org/{logo}"', page)
                self.assertIn('href="https://github.com/llmserde" aria-label="LLMSerde on GitHub"', header)
                self.assertIn('href="https://llmserde.substack.com/" aria-label="LLMSerde on Substack"', header)
                self.assertEqual(header.count('<svg aria-hidden="true"'), 2)

    def test_install_layout_survives_cached_document_styles(self):
        page = build.render('site/install.md', 'install.html')
        version = hashlib.sha256((build.SOURCE / 'style.css').read_bytes()).hexdigest()[:16]
        self.assertIn(f'href="style.css?v={version}"', page)
        self.assertIn(f'href="../style.css?v={version}"', build.render('docs/rfcs/README.md', 'rfcs/index.html'))
        self.assertIn('</header><div class="doc-layout"><nav class="toc"', page)
        self.assertIn('</ol></nav><div class="doc-body"><h2 id="nodejs-and-npm">', page)

    def test_install_commands_keep_copy_labels_and_stable_links(self):
        page = build.render('site/install.md', 'install.html')
        self.assertLess(page.index('<h1 '), page.index('aria-label="On this page"'))
        self.assertLess(page.index('id="nodejs-and-npm"'), page.index('id="python"'))
        ids = build.Links(page).ids
        self.assertTrue({'install-llmserde', 'rust-on-cratesio', 'debian-and-ubuntu',
                         'apt-or-aptitude', 'standalone-deb', 'try-the-cli',
                         'nodejs-and-npm', 'python'} <= ids)
        self.assertIn('<script src="copy.js" defer></script>', page)
        self.assertIn('copy.js', build.COPIED_ASSETS)
        self.assertIn('copy.js', build.Links(page).links)
        self.assertIn('src="copy.js"', build.render('site/index.md', 'index.html'))
        commands = re.findall(r'<pre tabindex="0"><code [^>]*data-copy="([^"]+)">', page)
        self.assertEqual(len(commands), page.count('<pre '))
        self.assertEqual(len(commands), len(set(commands)))
        self.assertIn('Node.js quick start', commands)
        self.assertIn('Python installation', commands)
        self.assertIn('CLI report example', commands)
        self.assertNotIn('Scores [8, 9,]', page)
        self.assertIn('llmserde-cli sanitize --report', page)
        self.assertIn('href="#demo"', page)
        self.assertIn('7CAB0A1FF4AD260BB8D472A74A5F4654E562B554', page)
        self.assertLess(page.index('sha256sum --check'), page.index('sudo install'))
        self.assertIn('<details>\n<summary>1. Add the signed repository once</summary>', page)
        self.assertIn('sudo aptitude install llmserde-cli', page)

    def test_install_paths_and_verified_packages(self):
        page = build.render('site/install.md', 'install.html')
        for text in ('llmserde-typed@=0.1.0', 'cargo install --locked llmserde-cli',
                     'https://llmserde.org/apt/', 'sudo apt install llmserde-cli',
                     'llmserde-cli_0.1.0-1_amd64.deb', 'sha256sum --check',
                     'npm install --save-exact llmserde@0.1.0', 'https://pypi.org/project/llmserde/0.1.0/',
                     'python -m pip install llmserde==0.1.0', 'llmserde-cli --version',
                     'getting-started.html#typescript-infer-from-runtime-validation'):
            self.assertIn(text, page)
        self.assertNotIn('Windows', page)
        self.assertEqual(re.findall(r'<h2 id="([^"]+)"', page), [
            'nodejs-and-npm', 'debian-and-ubuntu', 'rust-on-cratesio',
            'python', 'try-the-cli', 'demo'])
        first = re.search(r'<pre[^>]*><code[^>]*>(.*?)</code>', page, re.S)
        self.assertEqual(first[1].strip(), 'npm install --save-exact llmserde@0.1.0')
        self.assertIn('https://www.npmjs.com/package/llmserde/v/0.1.0', page)
        self.assertNotIn('main npm package is pending', page)
        self.assertNotIn('PyPI publication is pending', page)
        release = build.render('docs/LAUNCH.md', 'launch.html')
        self.assertIn('https://github.com/llmserde/llmserde-bindings/actions/runs/50251596816', release)
        self.assertIn('llmserde-win32-x64-msvc', release)
        self.assertIn('https://github.com/llmserde/llmserde-bindings/actions/runs/50256460451', release)
        self.assertIn('npm-root-0.1.0', release)
        self.assertNotIn('holding the main', release)
        quickstart = build.render('docs/GETTING_STARTED.md', 'getting-started.html')
        self.assertIn('https://pypi.org/project/llmserde/0.1.0/', quickstart)
        self.assertLess(quickstart.index('pip install llmserde==0.1.0'), quickstart.index('maturin=='))
        self.assertNotIn('PyPI and npm publication is pending', quickstart)
        self.assertIn('Windows x64 requires a source build', quickstart)
        self.assertIn('MSVC Rust toolchain', quickstart)

    def test_home_title_slot_is_required_and_unique(self):
        original = build.read_source
        home = original('site/index.md')
        for replacement in (b'', b'<!-- HERO_TITLE --><!-- HERO_TITLE -->'):
            with self.subTest(replacement=replacement):
                def read(path):
                    return home.replace(b'<!-- HERO_TITLE -->', replacement) if path == 'site/index.md' else original(path)
                with patch.object(build, 'read_source', side_effect=read):
                    with self.assertRaisesRegex(ValueError, 'HERO_TITLE'):
                        build.render('site/index.md', 'index.html')

    def test_reading_map_eyebrow_precedes_the_title(self):
        page = build.render('site/contract.md', 'contract.html')
        self.assertLess(page.index('<p class="eyebrow">'), page.index('<h1'))
        self.assertIn('class="doc-layout"', page)
        self.assertIn('class="doc-body"', page)
        self.assertIn('class="toc"', page)

    def test_headings_are_quiet_and_document_titles_are_permalinked(self):
        home = build.render('site/index.md', 'index.html')
        self.assertNotIn('class="heading-link"', home)
        self.assertNotIn('class="permalink"', home)
        self.assertIn('id="from-model-reply-to-application-code"', home)
        page = build.render('site/use.md', 'use.html')
        self.assertIn('<h2 id="choose-your-language"><a class="heading-link" '
                      'href="#choose-your-language" title="Link to this section">'
                      'Choose your language</a></h2>', page)
        toc = re.search(r'<nav class="toc".*?</nav>', page, re.S)[0]
        self.assertNotIn('heading-link', toc)
        self.assertNotIn('> #', toc)

    def test_heading_with_its_own_link_does_not_create_nested_links(self):
        original = build.read_source
        source = b'# Example\n\n## Read [the contract](contract.html)\n'
        with patch.object(build, 'read_source', side_effect=lambda path:
                          source if path == 'site/use.md' else original(path)):
            page = build.render('site/use.md', 'use.html')
        self.assertIn('<h2 id="read-the-contract">Read <a href="contract.html">the contract</a></h2>', page)

    def test_short_desktop_sidebar_can_scroll_without_hiding_destinations(self):
        css = (build.SOURCE / 'style.css').read_text()
        self.assertIn('@media(min-width:901px)', css)
        self.assertIn('max-height:calc(100vh - 4rem); overflow-y:auto;', css)


if __name__ == '__main__':
    unittest.main()
