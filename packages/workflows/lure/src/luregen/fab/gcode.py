"""Moved to `fabcore.fab.gcode` (#139). This alias keeps `luregen` imports working."""

import sys

from fabcore.fab import gcode

sys.modules[__name__] = gcode
