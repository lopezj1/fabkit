"""Moved to `fabcore.units` (#139). This alias keeps `luregen` imports working."""

import sys

from fabcore import units

sys.modules[__name__] = units
