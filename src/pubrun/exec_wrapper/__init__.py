"""Non-Python executable wrapper package for ``pubrun exec``.

This subpackage uses only the Python standard library and existing
``pubrun.capture`` helpers. It is intentionally kept lightweight and is never
imported by ``import pubrun`` or any import-mode submodule so Python host
scripts pay zero import overhead.
"""

__all__ = ()
