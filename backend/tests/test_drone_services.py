import os

from services import drone_services
from services.drone_services import save_upload


class FakeFileStorage:
    def __init__(self, filename, content=b"data"):
        self.filename = filename
        self._content = content

    def save(self, path):
        with open(path, "wb") as f:
            f.write(self._content)


def test_save_upload_sanitizes_path_traversal_filename():
    uploads_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(drone_services.__file__))), "uploads")
    fs = FakeFileStorage("../../evil.txt")
    path = save_upload(fs)
    try:
        assert os.path.commonpath([os.path.abspath(path), os.path.abspath(uploads_dir)]) == os.path.abspath(uploads_dir)
        assert ".." not in os.path.relpath(path, uploads_dir)
        assert os.path.basename(path) == "evil.txt"
    finally:
        if os.path.exists(path):
            os.remove(path)
