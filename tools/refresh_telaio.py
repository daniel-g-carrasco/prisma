#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Rewrite the derived parts of Casa's provenance from the files as they are.

After a kit file changes, three records must follow it: the fingerprints in
kit-sources.json, the exact patch under the file's title in
kit-deviazioni.md and, for the Python and resource files, the patch kept in
tests/casa/source-snapshot.zip. They are derived: this command computes
them, so nobody writes them by hand and two branches that touched the kit
are merged by running it again.

What a person still writes: the reason of a difference (the "reason" of the
file's row in kit-sources.json and the words under its title in
kit-deviazioni.md) and the row of a new file, with its origin. The command
names what is missing and changes nothing until it is there.

    python tools/refresh_telaio.py            rewrite what is stale
    python tools/refresh_telaio.py --check    say what is stale, exit 1 if anything is
    python tools/refresh_telaio.py --take-missing-from other.zip
        first add to the archive the origins it lacks and other.zip has
        (after a merge: the other branch's source-snapshot.zip)

Then tools/check_telaio.py must pass.
"""
import sys

sys.dont_write_bytecode = True

import argparse
import io
import json
import tempfile
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
sys.path.insert(0, str(ROOT / 'tools'))
from compile_po import compile_python
from casa.source_check import (BINARY_ASSETS, adoptable_files, digest, normalized, renamed,
                               qml_snapshot_member, snapshot_blob, source_patch)

SNAPSHOT = 'tests/casa/source-snapshot.zip'
PATCHES = 'provenance/patches/'
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
BLOCK = '\n```diff\n'


def section_with(body, patch):
    """The section's text with its diff block replaced, or added at its end."""
    block = f'{BLOCK}{patch}```\n'
    start = body.find(BLOCK)
    if start < 0:
        return body.rstrip('\n') + '\n' + block
    end = body.find('```\n', start + len(BLOCK))
    if end < 0:
        raise ValueError('a diff block is not closed')
    return body[:start] + block + body[end + 4:]


def refresh(root, extra_archive=None):
    """(new kit-sources text, new kit-deviazioni text, new archive members or None, problems, notes)."""
    root = Path(root)
    inventory = json.loads((root / 'kit-sources.json').read_text(encoding='utf8'))
    telaio, assets = inventory['telaio'], inventory['casa_provenance']
    folders = list(root.glob('src/*/gui/casa/qml/Casa'))
    if len(folders) != 1:
        raise ValueError('one host package expected')
    qml, casa = folders[0], folders[0].parent.parent
    package = casa.parent.parent.name
    deviations = (root / 'kit-deviazioni.md').read_text(encoding='utf8')
    head, *blocks = deviations.split('\n<!-- ')
    sections, order = {}, []
    for block in blocks:
        name, body = block.split(' -->\n', 1)
        sections[name] = body
        order.append(name)
    problems, notes = [], []

    with zipfile.ZipFile(root / SNAPSHOT) as archive:
        members = {info.filename: archive.read(info.filename) for info in archive.infolist()}
    before = dict(members)
    if extra_archive:
        with zipfile.ZipFile(extra_archive) as other:
            for info in other.infolist():
                if info.filename not in members and not info.filename.startswith(PATCHES):
                    members[info.filename] = other.read(info.filename)
                    notes.append(f'origin added to the archive: {info.filename}')
    archive = zipfile.ZipFile(io.BytesIO(packed(members)))

    rows = {row['file']: row for row in telaio['files']}
    actual = {path.relative_to(qml).as_posix(): path for path in qml.rglob('*.qml')}
    problems += [f'QML without a row in kit-sources.json (telaio.files): {name}' for name in sorted(actual.keys() - rows.keys())]
    problems += [f'row without its QML file: {name}' for name in sorted(rows.keys() - actual.keys())]
    identical = patched = 0
    for name in sorted(actual.keys() & rows.keys()):
        row = rows[name]
        try:
            original = archive.read(qml_snapshot_member(row))
        except KeyError:
            problems.append(f"origin missing from the archive: {row['source']} for {name}")
            continue
        source, target = renamed(original), normalized(actual[name].read_bytes())
        if digest(target) != row['sha256']:
            notes.append(f'fingerprint: {name}')
            row['sha256'] = digest(target)
        if source == target:
            identical += 1
            continue
        patched += 1
        if not row.get('reason', '').strip():
            problems.append(f'difference without a reason in kit-sources.json: {name}')
            continue
        patch = source_patch(source, target, row['source'], name)
        if name not in sections:
            sections[name] = f"### {name}\n\n{row['reason']}\n"
            order.append(name)
            notes.append(f'section added to kit-deviazioni.md: {name}')
        updated = section_with(sections[name], patch)
        if updated != sections[name]:
            notes.append(f'patch in kit-deviazioni.md: {name}')
            sections[name] = updated

    listed = set()
    for row in assets['files']:
        name = row['file'].replace('src/*/gui/casa/', f'{casa.relative_to(root).as_posix()}/', 1)
        listed.add(name)
        path, method = root / name, row['method']
        if method == 'compiled':
            # Rebuild from the approved sources, never from a binary left in the worktree.
            po = root / 'po/casa' / Path(row['origin']['file']).name
            member = f'provenance/catalogues/{po.stem}.mo'
            with tempfile.TemporaryDirectory() as folder:
                output = Path(folder) / 'casa.mo'
                compile_python(po, output)
                compiled = output.read_bytes()
            if members.get(member) != compiled:
                members[member] = compiled
                notes.append(f'catalogue in the archive: {name}')
            row['sha256'] = digest(compiled, True)
            continue
        if not path.is_file():
            continue
        binary = path.suffix in BINARY_ASSETS
        value = path.read_bytes()
        try:
            source = snapshot_blob(archive, row['origin'], binary)
        except ValueError as error:
            problems.append(f'{name}: {error}')
            continue
        changed = digest(value, binary) != row['sha256']
        if method == 'patch' and not binary:
            patch = source_patch(source, value, row['origin']['file'], row['file'])
            member = PATCHES + row['file'].replace('src/*/gui/casa/', 'casa/', 1) + '.diff'
            if not patch:
                problems.append(f'{name}: equal to its origin, its method is "copy", not "patch"')
                continue
            if members.get(member) != patch.encode('utf8'):
                members[member] = patch.encode('utf8')
                notes.append(f'patch in the archive: {name}')
        elif changed:
            problems.append(f'{name}: changed, but its method is "{method}": make it "patch", with the reason')
            continue
        if changed:
            notes.append(f'fingerprint: {name}')
            row['sha256'] = digest(value, binary)
    on_disk = {path.relative_to(root).as_posix() for folder in (casa, root / 'po/casa') for path in folder.rglob('*')
               if path.is_file() and path.suffix != '.pyc' and '__pycache__' not in path.parts
               and not (path.suffix == '.qml' and path.is_relative_to(qml)) and path != root / 'po/casa/casa.pot'}
    problems += [f'file without a row in kit-sources.json (casa_provenance.files): {name}'
                 for name in sorted(on_disk - listed)]

    counts = {'identical': identical, 'patched': patched, 'adoptable_count': len(adoptable_files(root, package))}
    for key, value in counts.items():
        if telaio.get(key) != value:
            notes.append(f'{key}: {telaio.get(key)} -> {value}')
            telaio[key] = value
    text = json.dumps(inventory, indent=2, ensure_ascii=False) + '\n'
    page = head + ''.join(f'\n<!-- {name} -->\n{sections[name]}' for name in order)
    return text, page, (members if members != before else None), problems, notes


def packed(members):
    """The archive's bytes: the same members always give the same file."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name in sorted(members):
            info = zipfile.ZipInfo(name, FIXED_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 0
            info.external_attr = 0o600 << 16
            archive.writestr(info, members[name], compresslevel=9)
    return buffer.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--root', type=Path, default=ROOT, help='the sample or the app (default: this one)')
    parser.add_argument('--check', action='store_true', help='write nothing; exit 1 when something is stale')
    parser.add_argument('--take-missing-from', type=Path, metavar='ZIP',
                        help='another source-snapshot.zip: its origins this archive lacks are added')
    args = parser.parse_args()
    root = args.root.resolve()
    text, page, members, problems, notes = refresh(root, args.take_missing_from)
    for line in problems:
        print(f'to do by hand: {line}')
    if problems:
        print('Nothing written.')
        return 2
    stale = []
    for name, new in (('kit-sources.json', text), ('kit-deviazioni.md', page)):
        if (root / name).read_bytes().replace(b'\r\n', b'\n') != new.encode('utf8'):
            stale.append(name)
            if not args.check:
                (root / name).write_bytes(new.encode('utf8'))
    if members is not None:
        stale.append(SNAPSHOT)
        if not args.check:
            (root / SNAPSHOT).write_bytes(packed(members))
    for line in notes:
        print(line)
    if not stale:
        print('Casa provenance is up to date.')
        return 0
    print(('Stale: ' if args.check else 'Rewritten: ') + ', '.join(stale))
    return 1 if args.check else 0


if __name__ == '__main__':
    raise SystemExit(main())
