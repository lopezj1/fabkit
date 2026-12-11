"""Moved to `fabcore.viewer.toolpath` (#139). This alias keeps `luregen` imports working."""

import sys

from fabcore.viewer import toolpath

sys.modules[__name__] = toolpath
