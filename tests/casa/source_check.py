# SPDX-License-Identifier: GPL-3.0-or-later
"""Check Casa's origins and reviewed transformations without another checkout."""
import difflib
import gettext
import hashlib
import io
import json
import re
import struct
import zipfile
from pathlib import Path

SOURCE_COMMIT = 'd9d62ec96c2f4b2008c03128fe70bc6a73e63245'
BINARY_ASSETS = {'.qsb', '.ttf', '.mo'}
# What an app takes from the kit besides the three folders: one list for the
# adoption tool, the provenance count and the tests. The tools are the ones
# the kit's tests run (test_telaio copies them with COPIED_TOOLS: a tool
# missing here left two tests of an adopting app unable to start).
ADOPTED_FOLDERS = ('po/casa', 'src/{package}/gui/casa', 'tests/casa')
COPIED_TOOLS = ('tools/check_telaio.py', 'tools/refresh_telaio.py')
ADOPTED_FILES = ('tools/check_surfaces.py', 'tools/bench_table.py', 'tools/bench_branches.py', 'tools/collaudo_scheda.py',
                 'tools/alignment.py', *COPIED_TOOLS, 'kit-sources.json', 'kit-deviazioni.md')


def adoptable_files(root, package):
    """The kit's files, relative to the sample's or the app's root."""
    root = Path(root)
    files = [path.relative_to(root).as_posix()
             for folder in ADOPTED_FOLDERS for path in sorted((root / folder.format(package=package)).rglob('*'))
             if path.is_file() and not {'__pycache__', 'locale'} & set(path.parts)]
    return files + list(ADOPTED_FILES)


def normalized(value):
    return value.replace(b'\r\n', b'\n')


def renamed(value):
    return normalized(value).replace(b'Meridiana', b'Casa').replace(b'meridiana', b'casa')


def digest(value, binary=False):
    return hashlib.sha256(value if binary else normalized(value)).hexdigest()


def source_patch(source, target, source_path, target_path):
    return ''.join(difflib.unified_diff(
        normalized(source).decode('utf8').splitlines(True),
        normalized(target).decode('utf8').splitlines(True),
        fromfile=source_path, tofile=target_path, n=0))


def qml_snapshot_member(row):
    """Later imports retain their own source revision, even when two controls share an origin."""
    if commit := row.get('source_commit'):
        return f"provenance/meridiana/{commit}/{row['source']}"
    return row['source']


def snapshot_blob(archive, origin, binary):
    repo, commit, path = (origin[key] for key in ('repo', 'commit', 'file'))
    # phosphor: the icons (docs/30-icone.md), from the npm archive of @phosphor-icons/core 2.1.1: its SHA-256 is the commit
    pattern = r'[0-9a-f]{64}' if repo == 'phosphor' else r'[0-9a-f]{40}'
    if repo not in {'meridiana', 'qtkit', 'model', 'phosphor'} or not re.fullmatch(pattern, commit):
        raise ValueError('invalid origin repository or commit')
    member = f'provenance/{repo}/{commit}/{path}'
    try:
        value = archive.read(member)
    except KeyError:
        raise ValueError(f'missing snapshot source: {member}') from None
    if digest(value, binary) != origin['sha256']:
        raise ValueError(f'snapshot changed: {member}')
    return value


def catalogue_entries(value):
    # GNU msgfmt and the bundled Python compiler use different MO encodings.
    return gettext.GNUTranslations(io.BytesIO(value))._catalog


def adoption(root):
    """The errors of an app that took the kit; [] in the model's own sample.

    The app's test of its copies (tests/test_impronte.py) is asked about the
    kit's files: a file changed only in the app, a manifest row written by
    hand. The kit is the same in every app: impronte/locali.json, where an
    app declares the variant of a common copy, never names a kit file. The
    kit's own tests hold every copy to the model's (the fingerprints in
    test_core, the origins in test_shell and test_telaio), so a declared
    variant of a kit file could only leave them red."""
    root = Path(root)
    manifest = root / 'impronte/kit.json'
    if not manifest.is_file():
        return []
    import test_impronte as copies
    kit = {row['target'] for row in json.loads(manifest.read_text(encoding='utf8'))['files']}
    lines = copies.fingerprint_problems(root) + copies.manifest_problems(root)
    errors = [line for line in lines if line.split(': ', 1)[0] in kit]
    errors += [f'{name}: a kit file is never a local variant (impronte/{copies.LOCAL}): bring the change to the '
               f'model, then adopt it' for name in sorted(set(copies.local_variants(root)) & kit)]
    return errors


def check_asset(archive, row, name, target):
    if not all(row[key].strip() for key in ('license', 'reason', 'decision')):
        return f'incomplete Casa provenance: {name}'
    origin = row['origin']
    method = row['method']
    binary = Path(name).suffix in BINARY_ASSETS
    source = snapshot_blob(archive, origin, binary and method != 'compiled')
    for reference in row.get('related', ()):
        snapshot_blob(archive, reference, False)
    if method == 'compiled':
        member = f"provenance/catalogues/{Path(origin['file']).stem}.mo"
        expected = archive.read(member)
        if digest(expected, binary=True) != row['sha256']:
            return f'snapshot changed: {member} for {name}'
        if target.is_file() and catalogue_entries(expected) != catalogue_entries(target.read_bytes()):
            return f'unreviewed compiled catalog: {name}'
        return None

    value = target.read_bytes()
    if digest(value, binary) != row['sha256']:
        kind = 'Casa file'
        if binary:
            kind = 'binary'
        elif name.endswith(('/tokens.py', '/style/design.py', '/style/theme_colors.py')):
            kind = 'token source'
        return f'unreviewed {kind}: {name}'
    if method == 'copy' and digest(value, binary) == digest(source, binary):
        return None
    if method == 'rename' and normalized(value) == renamed(source):
        return None
    if method == 'patch' and not binary:
        expected = source_patch(source, value, origin['file'], row['file'])
        patch_path = row['file'].replace('src/*/gui/casa/', 'casa/', 1)
        patch = f'provenance/patches/{patch_path}.diff'
        if expected and patch in archive.NameToInfo and archive.read(patch) == expected.encode('utf8'):
            return None
    return f'undocumented transformation: {name}'


def check_assets(root, casa, archive, data):
    if not data or not data.get('files') or not data.get('exclusions'):
        return ['missing Casa asset or exclusion inventory: kit-sources.json']
    expected = {}
    errors = []
    for row in data['files']:
        name = row['file'].replace('src/*/gui/casa/', f'{casa.relative_to(root).as_posix()}/', 1)
        if name in expected:
            errors.append(f'duplicate Casa provenance: {name}')
        expected[name] = row
    actual = {p.relative_to(root).as_posix() for directory in (casa, root / 'po/casa')
              for p in directory.rglob('*')
              if p.is_file() and p.suffix != '.pyc'
              and not (p.suffix == '.qml' and p.is_relative_to(casa / 'qml/Casa'))
              and '__pycache__' not in p.relative_to(root).parts
              and p != root / 'po/casa/casa.pot'}
    errors.extend(f'Casa file without origin: {name}' for name in actual - expected.keys())
    for name, row in expected.items():
        if name not in actual and row.get('method') != 'compiled':
            errors.append(f'missing Casa file: {name}')
            continue
        try:
            error = check_asset(archive, row, name, root / name)
        except (ValueError, KeyError, OSError, EOFError, struct.error) as exc:
            error = f'invalid Casa provenance: {name} ({exc})'
        if error:
            errors.append(error)
    for row in data['exclusions']:
        name = row['origin']['file']
        if not row.get('reason', '').strip():
            errors.append(f'exclusion without reason: {name}')
        if not all(row.get(key, '').strip() for key in ('license', 'decision')):
            errors.append(f'incomplete exclusion provenance: {name}')
        try:
            snapshot_blob(archive, row['origin'], row.get('binary', False))
        except (ValueError, KeyError) as exc:
            errors.append(f'invalid exclusion provenance: {name} ({exc})')
    return errors


def check_sources(root, overrides=None):
    """The errors of the kit's origins."""
    root = Path(root)
    manifest = root / 'kit-sources.json'
    if not manifest.is_file():
        return [f'missing provenance manifest: {manifest.name}']
    inventory = json.loads(manifest.read_text(encoding='utf8'))
    data = inventory.get('telaio', {})
    commit = data.get('commit', '<missing>')
    if commit != SOURCE_COMMIT:
        return [f'unexpected source commit in {manifest.name}: expected {SOURCE_COMMIT}, got {commit}']
    if not data.get('files'):
        return [f'missing T1 inventory: {manifest.name}']
    folders = list(root.glob('src/*/gui/casa/qml/Casa'))
    if len(folders) != 1:
        return ['one host package expected']
    folder = folders[0]
    qml_path = folder.relative_to(root).as_posix()
    actual = {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob('*.qml')}
    actual.update(overrides or {})
    expected = {row['file']: row for row in data['files']}
    errors = [f'QML without origin: {qml_path}/{name}' for name in actual.keys() - expected.keys()]
    errors += [f'missing QML: {qml_path}/{name}' for name in expected.keys() - actual.keys()]
    deviations = root / 'kit-deviazioni.md'
    sections = dict(block.split(' -->\n', 1)
                    for block in deviations.read_text(encoding='utf8').split('\n<!-- ')[1:]
                    if ' -->\n' in block)
    snapshot = 'tests/casa/source-snapshot.zip'
    with zipfile.ZipFile(root / snapshot) as archive:
        for name in actual.keys() & expected.keys():
            row = expected[name]
            target_path = f'{qml_path}/{name}'
            source_path = row['source']
            try:
                original = archive.read(qml_snapshot_member(row))
            except KeyError:
                errors.append(f'missing snapshot source: {snapshot}!{source_path} for {target_path}')
                continue
            if digest(original) != row['source_sha256']:
                errors.append(f'snapshot changed: {snapshot}!{source_path} for {target_path}')
                continue
            source, target = renamed(original), normalized(actual[name])
            if digest(target) != row['sha256']:
                errors.append(f'unreviewed change: {target_path}')
                continue
            if source != target:
                patch = source_patch(source, target, source_path, name)
                if not row.get('reason') or f'\n```diff\n{patch}```\n' not in sections.get(name, ''):
                    errors.append(f'undocumented difference: {target_path} ({deviations.name})')
        errors.extend(check_assets(root, folder.parent.parent, archive, inventory.get('casa_provenance')))
    return sorted(errors)
