# SPDX-License-Identifier: GPL-3.0-or-later
"""Measure a settled Quick window. All comparisons are in device pixels."""
import itertools
import math
import time
from collections import defaultdict

import _setup
from PySide6.QtGui import QFontMetricsF, QGuiApplication

from ._bar_geometry import (
    ancestors,
    bounds,
    card_name,
    head_margins,
    head_records,  # noqa: F401 - the hosts read the bars here (Quotario)
    visible,
)
from ._surface_probe import class_name


def margins(frame, inner):
    a, b, c, d = frame
    x, y, right, bottom = inner
    return x - a, y - b, c - right, d - bottom


def center_y(item):
    _, top, _, bottom = bounds(item)
    return (top + bottom) / 2


def baseline_y(item):
    return bounds(item)[1] + item.property('baselineOffset')


def row_records(window):
    """Measure live boxes of single-line strips in the kit and hosts."""
    ratio = window.devicePixelRatio()
    records = []

    def record(name, item, actual, expected):
        actual = [round(value * ratio, 3) for value in actual]
        expected = [round(value * ratio, 3) for value in expected]
        records.append({'kind': 'row', 'name': name, 'actual': actual, 'expected': expected,
                            'box': [round(value * ratio) for value in bounds(item)],
                            'ok': all(abs(value - target) <= .5 for value, target in zip(actual, expected, strict=True))})

    design = _setup.shared('gui.casa.style.design')
    rows = {'exportPreviewBar', 'cardToolsRow', 'statusButtons', 'statusNoticeButtons'}
    for item in visible(window.contentItem()):
        name = item.objectName()
        if name == 'cardSeam':
            card = item.parentItem()
            if card.property('bare') or not card.width():
                continue
            head = card.property('headRow').parentItem()
            if head.height():
                left, _, right, _ = margins(bounds(card), bounds(head))
                record('cardHead.margins', head, [left, right], [card.property('headInset')] * 2)
        elif name.startswith('phaseTitle_'):
            strip = item.parentItem().childItems()[0]
            group = item.parentItem().parentItem()
            buttons = [loader.childItems()[0] for loader in strip.childItems()
                       if loader.isVisible() and loader.childItems()
                       and loader.childItems()[0].objectName().startswith('tool_')]
            if not buttons:
                continue
            phase = next(parent for parent in ancestors(group) if parent.property('buttonHeight') is not None)
            strip_top = bounds(strip)[1]
            columns = {}
            for button in buttons:
                x, top, right, bottom = bounds(button)
                slot = button.parentItem().property('slot').toVariant()
                tall = slot['tall'] or button.property('mode') != 'small'
                height = strip.height() if tall else phase.property('buttonHeight')
                center = strip_top + slot['y'] + height / 2
                record(button.objectName() + '.slot', button, [bottom - top, center_y(button)], [height, center])
                # Split buttons reserve the arrow lane for the entire column.
                columns[x] = max(right, columns.get(x, right))
            positions = sorted(columns)
            if len(positions) > 1:
                record(name + '.gaps', group, [b - columns[a] for a, b in itertools.pairwise(positions)],
                       [design.Bar.GAP] * (len(positions) - 1))
        if name not in rows or not item.width() or not item.height():
            continue
        row = item
        children = sorted((item for item in row.childItems()
                           if item.isVisible() and item.width() > 0 and item.height() > 0), key=lambda item: bounds(item)[0])
        if not children:
            continue
        record(name + '.centers', row, [center_y(item) for item in children], [center_y(row)] * len(children))
        if len(children) > 1:
            record(name + '.gaps', row,
                   [bounds(right)[0] - bounds(left)[2] for left, right in itertools.pairwise(children)],
                   [row.property('spacing')] * (len(children) - 1))
        peers = defaultdict(list)
        for item in children:
            peers[class_name(item).split('_')[0]].append(item.height())
        for control, heights in peers.items():
            if len(heights) > 1:
                record(name + '.' + control + '.heights', row, heights, [heights[0]] * len(heights))
        if name != 'exportPreviewBar':
            continue
        host = row.parentItem()
        if host.objectName() == 'cardToolsRow' and not host.width():
            continue
        record(name + '.heights', row, [item.height() for item in children], [row.height()] * len(children))
        texts = [item for item in children if not item.inherits('QQuickAbstractButton')]
        record(name + '.baselines', row, [baseline_y(item) for item in texts], [baseline_y(texts[0])] * len(texts))
        card = next((item for item in ancestors(row) if item.property('headRow') is not None), None)
        if card is None:
            continue
        title = card.property('headRow').childItems()[0]
        if title.isVisible() and abs(center_y(title) - center_y(row)) < row.height():
            record(name + '.title', row, [center_y(row), baseline_y(texts[0])], [center_y(title), baseline_y(title)])
            record(name + '.margins', row, [bounds(card)[2] - bounds(children[-1])[2]],
                   [bounds(title)[0] - bounds(card)[0]])
    return records


def ink(image):
    # Include the 30% duotone layer. Ignore the faint antialiasing fringe.
    points = [(x, y) for y in range(image.height()) for x in range(image.width())
              if image.pixelColor(x, y).alpha() >= 64]
    if not points:
        raise AssertionError('No drawing in the icon')
    xs, ys = zip(*points)
    return (min(xs) + max(xs) + 1) / 2, (min(ys) + max(ys) + 1) / 2


def measure(window, design):
    dpr = window.devicePixelRatio()
    items = list(visible(window.contentItem()))
    named = {i.objectName(): i for i in items if i.objectName() and i.opacity() > 0}
    records = row_records(window)
    inset = design.Layout.PAD
    counts = defaultdict(int)

    def record(kind, name, actual, expected, box):
        actual = [round(x * dpr, 3) for x in actual]
        expected = [round(x * dpr, 3) for x in expected]
        counts[kind, name] += 1
        records.append({'kind': kind, 'name': name, 'index': counts[kind, name],
                        'actual': actual, 'expected': expected, 'box': [round(v * dpr) for v in box],
                        'ok': all(abs(x - y) <= .5 for x, y in zip(actual, expected, strict=True))})

    def check(kind, name, outer, inner):
        record(kind, name, margins(outer, inner), [inset] * 4, outer)

    header = named.get('phaseBar')
    if header:
        left, top, right, bottom = bounds(header)
        record('bar', 'phaseBar', [left, window.width() - right], [design.Layout.EDGE] * 2, bounds(header))
        top += header.property('rowHeight')
        groups = sorted((i for i in items if i.objectName().startswith('phaseTitle_')), key=lambda i: bounds(i)[0])
        for caption in groups:
            column = caption.property('parent')
            group = column.property('parent')
            strip = column.childItems()[0]
            x, y, r, b = bounds(strip)
            # Separator on the right, or the end of the group's reserved space.
            rule = next((i for i in group.childItems() if i is not column and i.isVisible()), None)
            end = bounds(rule)[0] if rule else r + right - bounds(named['phaseToolbar'])[2]
            name = caption.objectName()[11:]
            check('group', name, (left, top, end, bottom), bounds(column))
            left = end + (rule.width() if rule else 0)
            for loader in strip.childItems():
                for button in loader.childItems():
                    if not button.isVisible() or not button.objectName().startswith('tool_'):
                        continue
                    face = named.get(button.objectName() + 'Face', button)
                    check('button', button.objectName(), bounds(face), bounds(face.property('contentItem')))
                    arrow = named.get(button.objectName() + 'Arrow')
                    if arrow:
                        check('button', arrow.objectName(), bounds(arrow), bounds(arrow.property('contentItem')))
        for item in items:
            if item.objectName().endswith('Tab') and item.property('parent') is header:
                row = next((z for z in item.childItems() if class_name(z).startswith('QQuickRow')), None)
                if row:
                    check('phase', item.objectName(), bounds(item), bounds(row))

    for seam in items:
        if seam.objectName() != 'cardSeam':
            continue
        card = seam.property('parent')
        if card.property('bare') or not card.width():
            continue
        name = card_name(card)
        x, y, right, bottom = bounds(card)
        body = card.property('bodyItem')
        for kind, actual, expected in head_margins(card, design):
            record(kind, name, actual, expected, bounds(card))
        if not card.property('flush'):
            pad = card.property('bodyMargin')
            pad = pad if pad >= 0 else inset
            # its sides and foot: above it, the head's bars say how far it stands (head_margins)
            left, _top, end, under = margins((x, y, right, bottom), bounds(body))
            record('card', name, [left, end, under], [pad] * 3, bounds(card))

    for item in items:
        if class_name(item).startswith('Tabs'):
            check('tabs', item.objectName() or 'tabs', bounds(item), bounds(item.property('contentItem')))
        if item.property('embedded') and item.property('sheetWidth') is not None:
            # Keep the scrolling lane out of the inset on each side. The reading
            # column may be narrower and centred inside this padded area.
            body = next(i for i in visible(item) if i.objectName() == 'dataSheetBody')
            page = body.property('parent')
            lane = item.property('lane')
            record('inset', item.objectName(),
                   [page.x() - lane, body.y(), item.width() - page.x() - page.width() - lane,
                    page.height() - body.y() - body.height()], [inset] * 4, bounds(item))
            record('sheet', item.objectName(), [item.property('air'), item.property('sheetWidth')],
                   [inset, min(item.property('room'), item.property('maxWidth'))], bounds(item))

    if 'statusBar' in named:
        bar = named['statusBar']
        hint = named['statusHint']
        first = named.get('statusNoticeIcon', hint)
        buttons = [named[key] for key in ('statusPanelLeft', 'statusPanelBottom', 'statusPanelRight',
                                          'assistantTrust') if key in named]
        font = hint.property('font')
        cap = QFontMetricsF(font).tightBoundingRect('H').height()
        line = math.floor((bar.height() + cap) * dpr / 2 + .5) / dpr
        record('status', 'left/height/baseline/font',
               [bounds(first)[0], bar.height(), hint.y() + hint.property('baselineOffset'), font.pixelSize()],
               [design.Layout.EDGE, design.Size.CONTROL + 2 * design.Layout.FOOT, line, design.Type.SMALL], bounds(bar))
        if buttons:
            rule = named.get('statusRuleButtons')
            if rule:
                line_box = bounds(next(child for child in rule.childItems() if child.objectName() == 'barRule'))
                record('status', 'rule.gap/height',
                       [bounds(buttons[0])[0] - line_box[2], line_box[3] - line_box[1]],
                       [design.Space.L, design.Icon.CONTROL], bounds(bar))
            record('status', 'right', [window.width() - bounds(buttons[-1])[2]], [design.Layout.EDGE], bounds(bar))
        for index, button in enumerate(buttons):
            if index:
                record('status', button.objectName() + '.gap', [bounds(button)[0] - bounds(buttons[index-1])[2]],
                       [design.Space.XXS], bounds(button))
            record('status', button.objectName() + '.top/bottom',
                   [bounds(button)[1] - bounds(bar)[1], bounds(bar)[3] - bounds(button)[3]],
                   [design.Layout.FOOT] * 2, bounds(button))
            icon = button.property('contentItem').childItems()[0]
            record('status', button.objectName(), [button.width(), button.height(), icon.width(), icon.height()],
                   [design.Size.CONTROL] * 2 + [design.Icon.CONTROL] * 2, bounds(button))
        for label in items:
            if label.objectName() == 'phaseFaceIcon':
                face = label.property('parent').property('parent')
                size = design.Icon.TILE if face.property('large') else (
                    design.Icon.CONTROL if face.property('small') else design.Bar.ICON[face.property('mode')])
                record('size', face.objectName(), [label.width(), label.height()], [size] * 2, bounds(face))
            if label.objectName() == 'phaseFaceLabel':
                record('font', label.property('parent').property('parent').objectName(), [label.property('font').pixelSize()],
                       [design.Type.SMALL], bounds(label))

    grabs = []
    for icon in items:
        icon_name = icon.property('iconName') if icon.property('pixelWidth') is not None else ''
        if icon.objectName() == 'rowActionIcon':
            icon_name = 'minus'
        elif class_name(icon).startswith('Arrow') and icon.property('direction'):
            icon_name = 'arrow-' + icon.property('direction')
        if not icon_name or not icon.width() or not icon.height() or not icon.opacity():
            continue
        owner = next((a for a in ancestors(icon.property('parent')) if a.inherits('QQuickAbstractButton')), None)
        if not owner:
            continue
        name = owner.objectName() or str(owner.property('text') or class_name(owner).split('_')[0])
        # Labelled buttons reserve a separate icon slot. Icon-only buttons use their full hit area.
        labelled = any(i.property('text') and i.width() for i in visible(owner) if i.inherits('QQuickText'))
        slot = icon if labelled else owner
        if slot.property('parent').objectName() == 'menuMark':
            slot = slot.property('parent')
        # Compare raster edges in the same coordinate system as the sampled ink.
        x, y, r, b = (math.floor(v * dpr + .5) / dpr for v in bounds(slot))
        # Grab the rendered image, including its device-pixel alignment in the scene.
        # Grabbing the outer Item would clip its snapped right/bottom pixels at 1x.
        image_item = next((i for i in icon.childItems() if i.inherits('QQuickImage') and not i.property('source').isEmpty()), icon)
        # A quarter turn maps (0, 0) to a different corner. Measure
        # from the top left of the painted rectangle in scene coordinates.
        rect = image_item.mapRectToScene(image_item.boundingRect())
        px, py = (math.floor(v * dpr + .5) / dpr for v in (rect.x(), rect.y()))
        grab = image_item.grabToImage()
        if not grab:
            raise AssertionError(name)
        grabs.append((name + '/' + icon_name, grab, bounds(owner), image_item.width(), image_item.height(),
                      (x+r)/2 - px, (y+b)/2 - py))
    deadline = time.monotonic() + 10
    while any(grab.image().isNull() for _, grab, *_ in grabs):
        if time.monotonic() > deadline:
            raise AssertionError('Icon capture timed out')
        QGuiApplication.processEvents()
    for name, grab, box, width, height, cx, cy in grabs:
        image = grab.image()
        try:
            ix, iy = ink(image)
        except AssertionError as error:
            raise AssertionError(f'{name}: {error}') from error
        record('ink', name, [ix * width / image.width() - cx, iy * height / image.height() - cy], [0, 0], box)
    return records


def check_window(case, window, design, phase):
    records = measure(window, design)
    case.assertTrue({'group', 'button', 'phase', 'status', 'ink'} <= {r['kind'] for r in records}, phase)
    for row in records:
        if not row['ok']:
            with case.subTest(phase=phase, element=row['name'], kind=row['kind']):
                case.fail(str(row))
    return records
