"""Optional street-level fittings registered to the actual NL41 shop pivots."""


def eligible(city, b, extra, return_clear=None, *, steam=True):
    """Place working counters on independent shops, with optional exposed side walls."""
    from .layout import eligible as place

    return place(city, b, extra, return_clear, steam=steam)
