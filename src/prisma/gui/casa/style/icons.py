# SPDX-License-Identifier: GPL-3.0-or-later
"""The kit's icons in the theme's colours (docs/30-icone.md): Phosphor Duotone draws the stroke in currentColor and its
second layer, the only element with opacity="0.2", in the same colour; here the layer takes the theme's second colour.
The thin stroke is Phosphor's Light weight over the same second layer (it has the same shape in every weight)."""
import re
from functools import lru_cache

DUO_LAYER = b'opacity="0.2"'
STROKES = ('regular', 'light', 'auto')     # the setting "Stroke of the icons": Normal, Thin, Automatic
# The Icons group's defaults, the one place for them (Daniel 22/11/2026: «passiamo già direttamente al Light di Phosphor
# per tutto come predefinito»): the thin stroke everywhere, in the soft ink, over the neutral second colour.
DEFAULTS = {'iconStroke': 'light', 'iconInk': 'soft', 'iconDuo': 'neutral'}
LIGHT_MIN_DPR = 1.5                        # Light strokes need enough physical pixels
LIGHT_FROM = 24                            # Automatic: the thin stroke from this size up (logical pixels)
_LAYER = re.compile(rb'<[^<>]*opacity="0\.2"[^<>]*/>')
_BODY = re.compile(rb'<svg[^>]*>(.*)</svg>', re.DOTALL)


def drawing(name, resources, weight='regular'):
    """The Duotone SVG of `name`; with `weight` "light", the Light paths over the Duotone's second layer."""
    return _drawing(resources.icon(name), weight)


@lru_cache(maxsize=256)
def _drawing(path, weight):
    # The same immutable resource supplies every size, theme and enabled state.
    duotone = path.read_bytes()
    if weight != 'light':
        return duotone
    light = path.with_name(path.name.replace('-duotone.svg', '-light.svg')).read_bytes()
    if _LAYER.search(light):  # Family file marks already include their folded-corner layer.
        return light
    return duotone[:duotone.index(b'>') + 1] + _LAYER.search(duotone).group(0) + _BODY.search(light).group(1) + b'</svg>'


def svg(name, resources, color, duo, weight='regular'):
    """The SVG of `name` with the stroke in `color` and the second layer in `duo` (QColor, its alpha the opacity)."""
    layer = f'fill="{duo.name()}" opacity="{duo.alphaF():.2g}"'.encode('ascii')
    data = drawing(name, resources, weight)
    if name == 'book-open':
        # The Phosphor book's ink sits 16 viewBox units below its box centre.
        # Centre it before rasterization so the same correction follows the device pixel ratio.
        data = data.replace(b'viewBox="0 0 256 256"', b'viewBox="0 16 256 256"', 1)
    return data.replace(DUO_LAYER, layer).replace(b'currentColor', color.name().encode('ascii'))
