"""Moved to `fabcore.fab.router.ir` (#139). This alias keeps `luregen` imports working."""

import sys

from fabcore.fab.router import ir

sys.modules[__name__] = ir
