"""Moved to `fabcore.fab.router.heightmap` (#139). This alias keeps `luregen` imports working."""

import sys

from fabcore.fab.router import heightmap

sys.modules[__name__] = heightmap
