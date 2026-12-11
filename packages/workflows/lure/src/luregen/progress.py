"""Moved to `fabcore.progress` (#139). This alias keeps `luregen` imports working."""

import sys

from fabcore import progress

sys.modules[__name__] = progress
