"""Moved to `fabcore.fab.router.analyze` (#139). This alias keeps `luregen` imports working."""

import sys

from fabcore.fab.router import analyze

sys.modules[__name__] = analyze
