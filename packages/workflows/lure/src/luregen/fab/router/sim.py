"""Moved to `fabcore.fab.router.sim` (#139). This alias keeps `luregen` imports working."""

import sys

from fabcore.fab.router import sim

sys.modules[__name__] = sim
