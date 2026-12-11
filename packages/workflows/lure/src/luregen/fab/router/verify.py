"""Moved to `fabcore.fab.router.verify` (#139). This alias keeps `luregen` imports working."""

import sys

from fabcore.fab.router import verify

sys.modules[__name__] = verify
