"""Moved to `fabcore.viewer.binfmt` (#139). This alias keeps `luregen` imports working."""

import sys

from fabcore.viewer import binfmt

sys.modules[__name__] = binfmt
