import os
import re
import uuid

from django.utils import timezone

_UNSAFE_FILENAME_CHARS_RE = re.compile(r"[^\w.\-]")


class UploadPath:
    def __init__(self, folder):
        self.folder = folder

    def __call__(self, instance, filename):
        date = timezone.now()
        folder = str(self.folder or "").strip("/")
        raw_base = os.path.basename(str(filename or "").replace("\\", "/")).strip()
        stem, ext = os.path.splitext(raw_base)
        safe_stem = _UNSAFE_FILENAME_CHARS_RE.sub("_", stem).strip("._")[:60] or "file"
        safe_ext = re.sub(r"[^a-zA-Z0-9.]", "", ext.lower())[:12]
        unique_name = f"{uuid.uuid4().hex}_{safe_stem}{safe_ext}"
        if folder:
            return f"{folder}/{date:%Y/%m/%d/%H/%M}/{unique_name}"
        return f"{date:%Y/%m/%d/%H/%M}/{unique_name}"

    def deconstruct(self):
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}",
            [self.folder],
            {},
        )
