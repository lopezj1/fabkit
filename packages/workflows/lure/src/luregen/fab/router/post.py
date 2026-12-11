"""Moved to `fabcore.fab.router.post` (#139). This alias keeps `luregen` imports working."""

import sys

from fabcore.fab.router import post

sys.modules[__name__] = post
