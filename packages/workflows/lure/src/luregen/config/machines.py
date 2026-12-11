"""Moved to `fabcore.config.machines` (#138). This alias keeps `luregen` imports working."""

import sys

from fabcore.config import machines

sys.modules[__name__] = machines
