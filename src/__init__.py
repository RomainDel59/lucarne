"""Lucarne Nextcloud ExApp."""

import os

# The version is given to the image when a release builds it; the repository never holds it.
__version__ = os.getenv("LUCARNE_VERSION", "0.0.0")
