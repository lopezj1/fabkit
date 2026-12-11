"""Moved to `fabcore.fab.router.feeds` (#139). This alias keeps `luregen` imports working."""

import sys

from fabcore.fab.router import feeds

sys.modules[__name__] = feeds
