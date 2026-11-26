"""Stand-in for the `intelhex` package, which Opal Kelly's syzygy-tools.py imports at the top but uses only to merge
the DNA into an AVR firmware .hex (its -f option).  tools/make_dna.py runs syzygy-tools.py without -f, so nothing
here is ever called; this file only lets the import succeed without installing the package."""


class IntelHex:  # pragma: no cover
    def __init__(self, *a, **k):
        raise RuntimeError("intelhex stub: syzygy-tools.py's firmware merge (-f) is not used by this project")
