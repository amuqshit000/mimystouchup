"""Static files storage for local development.

Production uses hashed file names (CompressedManifestStaticFilesStorage), so browsers always fetch
a changed file. Development serves plain names, which browsers cache, so a rebuilt stylesheet or
script could be ignored and the page would look broken. This adds "?v=<last modified time>" to
each static URL, so every change is downloaded fresh.
"""

import os

from django.contrib.staticfiles import finders
from django.contrib.staticfiles.storage import StaticFilesStorage


class VersionedStaticFilesStorage(StaticFilesStorage):
    def url(self, name):
        url = super().url(name)
        path = finders.find(name)
        if isinstance(path, str) and os.path.exists(path):
            url += f"?v={int(os.path.getmtime(path))}"
        return url
