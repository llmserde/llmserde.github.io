#!/usr/bin/env python3
"""Export a verified clean-source build into this repository's published tree.

No network, Git writes, Pages settings or publication are performed.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import subprocess

ROOT = Path(__file__).resolve().parent
MANIFEST = 'build-manifest.json'
REPOSITORY = 'llmserde/llmserde'
BUILD_DIR = '_build'
REPOSITORY_NAME = 'llmserde.github.io'
DISCOVERY_FILES = {'llms.txt', 'llms-full.txt', 'ed30a5dcf580aaf6839a88d4b4543695.txt'}
DEMO_FILES = {'parser.wasm', 'demo.js', 'demo.css', 'demo-data.json'}
FIXED_FILES = {'CNAME', '.nojekyll', 'LICENSE-MIT', 'LICENSE-APACHE',
               'SOURCE.json', 'sitemap.xml', 'robots.txt', 'favicon.svg',
               'logo-llmserde.jpg', 'copy.js'} | DISCOVERY_FILES | DEMO_FILES
# Older identified exports can predate the optional images and Copy controls.
REQUIRED_FILES = (FIXED_FILES - {'logo-llmserde.jpg', 'copy.js'}) | {'index.html', 'style.css'}
IDENTITY_KEYS = {'source_repository', 'source_sha', 'source_dirty', 'domain', 'mail_status'}
# This repository's own source and tooling. The exporter never reads, writes,
# hashes or deletes these; everything else at the destination root is either
# generated output it owns or unmanaged content it refuses to touch. Earlier
# identified exports generated `README.md`, which is now hand-written here.
REPOSITORY_OWNED = {'source', 'parser', 'build.py', 'export.py', 'tests', 'requirements.txt',
                    '.gitignore', 'README.md', BUILD_DIR, '.git', '__pycache__'}
# What a build renders from. Publishing a build changes only the generated
# tree, so a build stays current while these paths are unchanged.
SITE_SOURCE = ('source', 'parser', 'build.py', 'export.py', 'requirements.txt')


def git(root, *args):
    result = subprocess.run(['git', '-C', str(root), *args], check=True,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    return result.stdout.decode('utf-8').strip()


def site_status(root):
    """This repository's working-tree state, ignoring the build directory."""
    lines = git(root, 'status', '--porcelain', '--untracked-files=all').splitlines()
    return [line for line in lines if not line[3:].startswith(BUILD_DIR + '/')]


def repository_owned(name):
    return PurePosixPath(name).parts[0] in REPOSITORY_OWNED


def site_source_unchanged(root, sha, head):
    """True when the build's commit and HEAD render the same site."""
    if sha == head:
        return True
    try:
        git(root, 'cat-file', '-e', sha + '^{commit}')
    except subprocess.CalledProcessError as error:
        raise ValueError('build identifies a commit this repository does not have') from error
    return not git(root, 'diff', '--name-only', sha, head, '--', *SITE_SOURCE)


def no_symlink_ancestors(path):
    for candidate in [path, *path.parents]:
        if candidate.is_symlink():
            raise ValueError('symlink in export path')


def safe_name(name, *, owned_ok=False):
    if not isinstance(name, str) or not name or '\\' in name or ':' in name or '\x00' in name:
        raise ValueError('unsafe manifest path')
    path = PurePosixPath(name)
    if path.is_absolute() or path.as_posix() != name or any(p in {'.', '..'} for p in path.parts):
        raise ValueError('unsafe manifest path')
    if owned_ok and (repository_owned(name) or name == 'social-preview.png'):
        return name
    if name not in FIXED_FILES:
        if path.suffix not in {'.html', '.css'} or any(p.startswith('.') for p in path.parts):
            raise ValueError('manifest includes a non-site file')
    return name


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate manifest key')
        result[key] = value
    return result


def manifest(data, *, previous=False):
    """Validate a build identity. `previous` reads an already published tree,
    whose manifest may predate this repository owning its own source."""
    value = json.loads(data, object_pairs_hook=unique_object)
    accepted = [IDENTITY_KEYS | {'site_source_sha', 'files'}]
    if previous:
        accepted.append(IDENTITY_KEYS | {'files'})
    if not isinstance(value, dict) or set(value) not in accepted:
        raise ValueError('unexpected build manifest shape')
    if value['domain'] != 'llmserde.org' or value['mail_status'] != 'maintainer_confirmed':
        raise ValueError('unexpected domain or unverified mail claim')
    if value['source_dirty'] is not False or value['source_repository'] != REPOSITORY:
        raise ValueError('build must identify clean canonical source')
    for key in ('source_sha', 'site_source_sha'):
        if key in value and not (isinstance(value[key], str) and re.fullmatch('[0-9a-f]{40}', value[key])):
            raise ValueError('build source must be an immutable full SHA')
    # Accept the previous published tree when upgrading, but require all
    # discovery and demo files in a newly produced build.
    required = REQUIRED_FILES - (DISCOVERY_FILES | DEMO_FILES) if previous else REQUIRED_FILES
    if not isinstance(value['files'], dict) or not required.issubset(value['files']):
        raise ValueError('build manifest lacks required site files')
    for name, digest in value['files'].items():
        safe_name(name, owned_ok=previous)
        if not isinstance(digest, str) or not re.fullmatch('[0-9a-f]{64}', digest):
            raise ValueError('invalid file hash')
    if previous:
        # Repository-owned paths a previous export managed are left alone now.
        value['files'] = {name: digest for name, digest in value['files'].items()
                          if not repository_owned(name)}
    elif any(repository_owned(name) for name in value['files']):
        raise ValueError('build manifest claims a repository-owned path')
    return value


def inventory(root, *, destination=False):
    """List ordinary files; never follow symlinks, including within .git names."""
    if not root.exists():
        return set()
    if not root.is_dir():
        raise ValueError('export tree is not a directory')
    result = set()
    for directory, dirs, files in os.walk(root, followlinks=False):
        if destination and Path(directory) == root:
            # A Git worktree's .git can be an ordinary file or a directory, and
            # this repository's own source sits beside the published output.
            dirs[:] = [name for name in dirs if name not in REPOSITORY_OWNED]
            files = [name for name in files if name not in REPOSITORY_OWNED]
        for name in dirs + files:
            path = Path(directory) / name
            if path.is_symlink():
                raise ValueError('symlinks are not exportable')
        for name in files:
            path = Path(directory) / name
            if not path.is_file():
                raise ValueError('non-regular export file')
            result.add(path.relative_to(root).as_posix())
    return result


def verified_files(root, *, destination=False):
    actual = inventory(root, destination=destination)
    data = (root / MANIFEST).read_bytes()
    identity = manifest(data, previous=destination)
    if actual != set(identity['files']) | {MANIFEST}:
        raise ValueError('unexpected or missing files in export tree')
    contents = {}
    for name, digest in identity['files'].items():
        contents[name] = (root / name).read_bytes()
        if hashlib.sha256(contents[name]).hexdigest() != digest:
            raise ValueError('export file hash mismatch: ' + name)
    source_identity = json.loads(contents['SOURCE.json'], object_pairs_hook=unique_object)
    if json.dumps(source_identity, sort_keys=True) != json.dumps({key: value for key, value in identity.items() if key != 'files'}, sort_keys=True):
        raise ValueError('SOURCE.json and build manifest disagree')
    if contents['CNAME'] != b'llmserde.org\n':
        raise ValueError('CNAME does not match verified domain')
    contents[MANIFEST] = data
    return identity, contents


def export_site(destination=None, *, source_root=ROOT):
    source_root = Path(source_root).resolve()
    requested = Path(source_root if destination is None else destination).absolute()
    if '..' in requested.parts or requested.name != REPOSITORY_NAME:
        raise ValueError('destination must be the dedicated llmserde.github.io tree')
    no_symlink_ancestors(requested)
    destination = requested.resolve()
    if destination != source_root:
        raise ValueError('this exporter publishes into its own repository root')
    if site_status(source_root):
        raise ValueError('site repository is dirty')
    head = git(source_root, 'rev-parse', 'HEAD')
    build = source_root / BUILD_DIR
    no_symlink_ancestors(build)
    identity, contents = verified_files(build)
    if not site_source_unchanged(source_root, identity['site_source_sha'], head):
        raise ValueError('build predates a committed change to the site source')
    previous = set()
    if inventory(destination, destination=True):
        if not (destination / MANIFEST).is_file():
            raise ValueError('destination contains unmanaged files')
        _, old_contents = verified_files(destination, destination=True)
        previous = set(old_contents)
    for name in contents:
        target = destination / name
        if target.exists() and not target.is_file():
            raise ValueError('destination directory conflicts with an exported file')
        for parent in target.parents:
            if parent == destination:
                break
            if parent.exists() and not parent.is_dir():
                raise ValueError('destination file conflicts with an exported directory')
    # Validation is complete before the first write or deletion. Retain the
    # verified source bytes so a later source-file change cannot enter export.
    destination.mkdir(parents=True, exist_ok=True)
    for name, data in contents.items():
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    stale = previous - set(contents)
    for name in stale:
        (destination / name).unlink()
    # Remove only empty directories that previously held our stale files.
    for name in sorted(stale, key=lambda n: len(PurePosixPath(n).parts), reverse=True):
        parent = (destination / name).parent
        while parent != destination:
            try:
                parent.rmdir()
            except OSError:
                break
            parent = parent.parent
    return {'source_sha': identity['source_sha'], 'site_source_sha': head,
            'destination': str(destination), 'files': len(contents),
            'removed_owned_files': sorted(stale)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, nargs='?', default=None,
                        help='published tree to write (default: this repository root)')
    args = parser.parse_args()
    try:
        print(json.dumps(export_site(args.destination), sort_keys=True))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        raise SystemExit('site export refused: ' + str(error)) from error
