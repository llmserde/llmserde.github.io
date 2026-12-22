"""Discriminating local export tests; no remote repositories or publication."""
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

spec = importlib.util.spec_from_file_location('site_export', Path(__file__).resolve().parents[1] / 'export.py')
export = importlib.util.module_from_spec(spec)
spec.loader.exec_module(export)


class ExportTests(unittest.TestCase):
    """The published tree and its builder now share one repository, so the
    fixture is a site repository holding `_build/` beside its own output."""

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='llmserde-site-export-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'llmserde.github.io'
        self.dest = self.root
        self.root.mkdir()
        self.build = self.root / export.BUILD_DIR
        subprocess.run(['git', 'init', '-q', str(self.root)], check=True)
        (self.root / '.gitignore').write_text('/_build/\n__pycache__/\n')
        self.commit()
        self.write_build()

    def commit(self):
        """Publish the fixture's working tree; a later build must identify the
        commit it was built from, so record the new HEAD."""
        subprocess.run(['git', '-C', str(self.root), 'add', '-A'], check=True)
        subprocess.run(['git', '-C', str(self.root), '-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                        'commit', '-qm', 'fixture', '--allow-empty'], check=True)
        self.sha = export.git(self.root, 'rev-parse', 'HEAD')

    def write_build(self, extra=None, sha=None):
        self.build.mkdir(parents=True, exist_ok=True)
        files = {name: ('fixture ' + name).encode() for name in export.REQUIRED_FILES}
        files.update(extra or {})
        provenance = {'source_repository': export.REPOSITORY, 'source_sha': 'c' * 40, 'source_dirty': False,
                      'site_source_sha': sha or self.sha, 'domain': 'llmserde.org',
                      'mail_status': 'maintainer_confirmed'}
        files['SOURCE.json'] = json.dumps(provenance).encode()
        files['CNAME'] = b'llmserde.org\n'
        for name, data in files.items():
            path = self.build / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.identity = {**provenance, 'files': {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}}
        self.save_manifest()

    def save_manifest(self):
        (self.build / export.MANIFEST).write_text(json.dumps(self.identity))

    def run_export(self, destination=None):
        return export.export_site(destination, source_root=self.root)

    def published(self):
        """Every destination file the exporter is allowed to manage."""
        return {path.relative_to(self.dest).as_posix(): path.read_bytes()
                for path in sorted(self.dest.rglob('*'))
                if path.is_file() and not export.repository_owned(path.relative_to(self.dest).as_posix())}

    def assert_refused(self, destination=None):
        before = self.published()
        with self.assertRaises((ValueError, OSError)):
            self.run_export(destination)
        self.assertEqual(before, self.published(), 'refused export mutated the published tree')

    def test_export_update_remove_owned_and_preserve_repository_files(self):
        self.write_build({'old/index.html': b'old'})
        self.run_export()
        (self.root / 'source').mkdir()
        (self.root / 'source/index.md').write_text('# page')
        self.commit()
        (self.build / 'old/index.html').unlink()
        self.write_build({'new.html': b'new'})
        result = self.run_export()
        self.assertEqual(result['removed_owned_files'], ['old/index.html'])
        self.assertFalse((self.dest / 'old').exists())
        self.assertEqual((self.dest / 'new.html').read_bytes(), b'new')
        self.assertEqual((self.dest / 'source/index.md').read_text(), '# page')
        self.assertTrue((self.dest / '.git/config').is_file())
        self.assertEqual(result['source_sha'], 'c' * 40)

    def test_repository_source_and_tooling_are_not_unmanaged_content(self):
        self.run_export()
        self.commit()
        for name, data in [('source/index.md', '# page'), ('build.py', 'pass\n'),
                           ('parser/src/lib.rs', '// adapter'),
                           ('tests/test_x.py', 'pass\n'), ('README.md', '# hand written\n'),
                           ('requirements.txt', 'Markdown\n')]:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(data)
        self.commit()
        self.write_build()
        self.run_export()
        self.assertEqual((self.dest / 'README.md').read_text(), '# hand written\n')
        self.assertEqual((self.dest / 'source/index.md').read_text(), '# page')

    def test_upgrade_retires_only_the_verified_previous_preview(self):
        self.run_export()
        old = 'social-preview.png'
        (self.dest / old).write_bytes(b'old preview')
        files = self.identity['files']
        files[old] = hashlib.sha256(b'old preview').hexdigest()
        with self.assertRaisesRegex(ValueError, 'non-site file'):
            export.manifest(json.dumps(self.identity))
        for name in export.DEMO_FILES:
            del files[name]
            (self.dest / name).unlink()
        (self.dest / export.MANIFEST).write_text(json.dumps(self.identity))
        self.commit()
        self.write_build()
        result = self.run_export()
        self.assertEqual(result['removed_owned_files'], [old])
        self.assertFalse((self.dest / old).exists())
        for name in export.DEMO_FILES:
            self.assertTrue((self.dest / name).is_file())

    def test_export_requires_all_demo_assets(self):
        for name in export.DEMO_FILES:
            with self.subTest(asset=name):
                files = self.identity['files'].copy()
                del files[name]
                with self.assertRaisesRegex(ValueError, 'required site files'):
                    export.manifest(json.dumps({**self.identity, 'files': files}))

    def test_previous_export_manifest_without_site_sha_or_owned_readme(self):
        """An identified export made before this repository owned its source
        lists `README.md` and no `site_source_sha`; replacement keeps the
        hand-written file and does not delete it as stale output."""
        self.run_export()
        (self.dest / 'README.md').write_text('# hand written\n')
        legacy = {key: value for key, value in self.identity.items() if key != 'site_source_sha'}
        legacy['files'] = {**legacy['files'],
                           'README.md': hashlib.sha256(b'# hand written\n').hexdigest()}
        (self.dest / 'SOURCE.json').write_bytes(json.dumps({k: v for k, v in legacy.items() if k != 'files'}).encode())
        legacy['files']['SOURCE.json'] = hashlib.sha256((self.dest / 'SOURCE.json').read_bytes()).hexdigest()
        (self.dest / export.MANIFEST).write_text(json.dumps(legacy))
        self.commit()
        self.write_build()
        self.run_export()
        self.assertEqual((self.dest / 'README.md').read_text(), '# hand written\n')
        self.assertIn('site_source_sha', json.loads((self.dest / 'SOURCE.json').read_text()))

    def test_build_survives_a_publishing_commit_but_not_a_source_change(self):
        """Committing the generated tree does not stale a build; committing a
        change to `source/` or the tooling does."""
        self.run_export()
        self.commit()
        self.run_export()
        (self.root / 'source').mkdir(exist_ok=True)
        (self.root / 'source/index.md').write_text('# edited')
        self.commit()
        self.assert_refused()

    def test_build_from_an_unknown_site_commit(self):
        self.write_build(sha='f' * 40)
        self.assert_refused()

    def test_unrecognized_mail_status_invalidates_previous_and_new_exports(self):
        for status in ('pending', 'verified', 'delivery_test_passed'):
            with self.subTest(status=status):
                data = json.dumps({**self.identity, 'mail_status': status}).encode()
                for previous in (False, True):
                    with self.assertRaisesRegex(ValueError, 'unverified mail claim'):
                        export.manifest(data, previous=previous)

    def test_build_manifest_must_identify_its_site_commit(self):
        self.identity.pop('site_source_sha')
        (self.build / 'SOURCE.json').write_bytes(json.dumps({k: v for k, v in self.identity.items() if k != 'files'}).encode())
        self.identity['files']['SOURCE.json'] = hashlib.sha256((self.build / 'SOURCE.json').read_bytes()).hexdigest()
        self.save_manifest()
        self.assert_refused()

    def test_build_manifest_cannot_claim_a_repository_owned_path(self):
        for name in ['README.md', 'source/index.md', 'build.py', '_build/index.html']:
            with self.subTest(name=name):
                self.write_build()
                self.identity['files'][name] = '0' * 64
                self.save_manifest()
                self.assert_refused()

    def test_unmanaged_directory_collision_refused_before_writes(self):
        (self.root / 'index.html').mkdir()
        (self.root / 'index.html/keep.txt').write_text('directory')
        self.commit()
        self.write_build()
        self.assert_refused()
        self.assertEqual((self.dest / 'index.html/keep.txt').read_text(), 'directory')

    def test_hash_mismatch(self):
        (self.build / 'index.html').write_text('tampered')
        self.assert_refused()

    def test_dirty_site_repository(self):
        (self.root / 'private.txt').write_text('not committed')
        self.assert_refused()

    def test_untracked_build_output_alone_is_not_dirty(self):
        self.assertEqual(export.site_status(self.root), [])

    def test_wrong_site_sha_repository_or_dirty_claim(self):
        for key, value in [('site_source_sha', '0' * 40), ('source_sha', 'not-a-sha'),
                           ('source_repository', 'other/repo'), ('source_dirty', True),
                           ('domain', 'other.org'), ('mail_status', 'verified')]:
            with self.subTest(key=key):
                self.write_build()
                self.identity[key] = value
                self.save_manifest()
                self.assert_refused()

    def test_unexpected_private_file(self):
        (self.build / '.env').write_text('private fixture')
        self.assert_refused()

    def test_manifest_cannot_authorize_private_or_unsafe_path(self):
        for name in ['.env', '../private.html', '/private.html', 'a/../../private.html', 'a\\private.html', '.git/config', 'a//b.html', 'C:/private.html']:
            with self.subTest(name=name):
                self.write_build()
                self.identity['files'][name] = '0' * 64
                self.save_manifest()
                self.assert_refused()

    def test_wrong_destination_and_subdirectory(self):
        for dest in [self.root.parent, self.root.parent / 'marketing',
                     self.root / 'llmserde.github.io', self.root / export.BUILD_DIR]:
            with self.subTest(dest=dest), self.assertRaises(ValueError):
                self.run_export(dest)

    def test_source_and_destination_symlinks(self):
        target = self.root.parent / 'index.html'
        target.write_text('outside')
        (self.build / 'index.html').unlink()
        (self.build / 'index.html').symlink_to(target)
        self.assert_refused()
        self.assertEqual(target.read_text(), 'outside')
        (self.build / 'index.html').unlink()
        self.write_build()
        alias = self.root.parent / 'alias'
        alias.mkdir()
        (alias / 'llmserde.github.io').symlink_to(self.root, target_is_directory=True)
        self.assert_refused(alias / 'llmserde.github.io')

    def test_unmanaged_destination_file_refused_without_mutation(self):
        self.run_export()
        (self.dest / 'private.txt').write_text('retain')
        self.commit()
        self.write_build()
        self.assert_refused()
        self.assertEqual((self.dest / 'private.txt').read_text(), 'retain')

    def test_modified_owned_file_refused_without_overwrite(self):
        self.run_export()
        (self.dest / 'index.html').write_text('concurrent work')
        self.commit()
        self.write_build()
        self.assert_refused()
        self.assertEqual((self.dest / 'index.html').read_text(), 'concurrent work')


if __name__ == '__main__':
    unittest.main()
