"""Moved to `fabcore.fab.router.post_config` (#139). This alias keeps `luregen` imports working."""

import sys

from fabcore.fab.router import post_config

sys.modules[__name__] = post_config
