"""Late-shift shop cables and individual shades carried by actual arcade beams."""

from .layout import plan


def dress(m, out):
    from .fittings import cast

    for span in plan(out):
        cast(m, span)
