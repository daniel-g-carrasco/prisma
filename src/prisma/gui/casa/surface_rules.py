# SPDX-License-Identifier: GPL-3.0-or-later
"""R658 and R624 source guards. Exceptions match individual drawing statements."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path


def violations(directory, exceptions=None):
    directory = Path(directory)
    if exceptions is None:
        exceptions = json.loads(Path(__file__).with_name('surface_exceptions.json').read_text(encoding='utf8'))
    found = []
    used = Counter()
    for path in sorted(directory.rglob('*.qml')):
        name = path.relative_to(directory).as_posix()
        code = '\n'.join(line.split('//', 1)[0] for line in path.read_text(encoding='utf8').splitlines())
        if name != 'Surface.qml':
            for line in code.splitlines():
                if re.search(r'\bradius\s*:', line):
                    key = name + ':' + line.strip()
                    if key not in exceptions:
                        found.append(f'{name}: local radius: {line.strip()}')
                    else:
                        used[key] += 1
            if re.search(r'\blayer\.(effect|enabled)\b|\b(ShaderEffect|MultiEffect|OpacityMask|Gradient)\s*\{', code):
                approved = json.loads(Path(__file__).with_name('compositors.json').read_text(encoding='utf8'))
                digest = hashlib.sha256(path.read_bytes().replace(b'\r\n', b'\n')).hexdigest()
                if approved.get(name) != digest:
                    found.append(f'{name}: competing compositor, use Surface')
    for key, rule in exceptions.items():
        if not isinstance(rule, dict) or not rule.get('reason') or used[key] != rule.get('count'):
            found.append(f'obsolete or unexplained exception: {key}')
    return found


def scrolling_violations(directory):
    """Report custom masks and rounded scroll frames in an application's QML.

    Balance braces so a radius on a button beside a list is independent of the
    list. Strings and comments may contain braces or examples of QML.
    """
    token = re.compile(r"""//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[\w.]+|[^\s]""", re.DOTALL)
    found = []
    for path in sorted(Path(directory).rglob('*.qml')):
        stack = []
        previous = ''
        for match in token.finditer(path.read_text(encoding='utf8')):
            word = match.group()
            if word.startswith(('//', '/*')):
                continue
            if word == '{':
                stack.append([previous.split('.')[-1], [], False, False])
            elif word == '}' and stack:
                kind, words, scrolling, rounded_background = stack.pop()
                scrolling |= kind in {'ScrollView', 'Flickable', 'ListView', 'TableView', 'DataTable', 'Tree', 'List', 'ScrollPage'}
                fields = ' '.join(words)
                rounded = 'radius :' in fields
                if ((scrolling and rounded and 'clip : true' in fields)
                        or (kind == 'ScrollView' and rounded_background)
                        or (kind in {'ShaderEffect', 'MultiEffect'} and stack and 'layer.effect' in stack[-1][1][-3:]
                            and (kind == 'ShaderEffect' or 'maskEnabled : true' in fields)) or kind == 'OpacityMask'):
                    found.append(f'{path.name}: local scroll mask or frame, use Surface')
                if stack:
                    stack[-1][2] |= scrolling
                    if stack[-1][1][-3:-1] == ['background', ':'] and rounded:
                        stack[-1][3] = True
            elif stack:
                stack[-1][1].append(word)
            previous = word
    return found
