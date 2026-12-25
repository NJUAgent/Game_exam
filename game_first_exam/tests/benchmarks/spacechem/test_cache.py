"""Exercise the actual shared Dockerfile install step without making network requests."""
import hashlib
import io
from pathlib import Path
from tempfile import TemporaryDirectory
import tarfile
import unittest
from unittest.mock import patch

TASKS = Path(__file__).resolve().parents[3] / 'tasks/spacechem'
PIN = '944cbabe58a2c599a30141bc0220c31963205c33e69b43b414dd5da6adaf957f'


class TestCache(unittest.TestCase):
    def setUp(self):
        docs = [p.read_text() for p in TASKS.glob('*/environment/Dockerfile')]
        self.assertEqual(len(docs), 55)
        self.assertEqual(len(set(docs)), 1)
        self.assertIn('sharing=locked', docs[0])
        body = docs[0].split("python - <<'PYTHON'\n")[1].split('\nPYTHON')[0]
        self.assertIn(PIN, body)
        archive = io.BytesIO()
        with tarfile.open(fileobj=archive, mode='w:gz') as tar:
            info = tarfile.TarInfo('bin/codex')
            info.size = 2
            tar.addfile(info, io.BytesIO(b'ok'))
        self.data = archive.getvalue()
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cache = self.root / 'codex.tgz'
        self.code = (body.replace('/cli/codex.tgz', str(self.cache))
                     .replace("'/opt'", repr(str(self.root/'out')))
                     .replace(PIN, hashlib.sha256(self.data).hexdigest()))

    def check_install(self, downloads):
        with patch('urllib.request.urlopen', return_value=io.BytesIO(self.data)) as fetch:
            exec(self.code, {})
        self.assertEqual(fetch.call_count, downloads)
        self.assertEqual(self.cache.read_bytes(), self.data)
        self.assertEqual((self.root/'out/bin/codex').read_bytes(), b'ok')

    def test_empty(self):
        self.check_install(1)

    def test_partial(self):
        self.cache.write_bytes(b'partial')
        self.check_install(1)
        self.check_install(0)

    def test_valid(self):
        self.cache.write_bytes(self.data)
        self.check_install(0)

    def test_bad_response_is_never_published(self):
        self.cache.write_bytes(b'partial')
        with patch('urllib.request.urlopen', return_value=io.BytesIO(b'wrong')):
            with self.assertRaisesRegex(ValueError, 'Invalid Codex'):
                exec(self.code, {})
        self.assertEqual(list(self.root.iterdir()), [])
        self.check_install(1)

    def test_interrupted_transfer(self):
        def interrupt(source, target):
            target.write(b'partial')
            self.assertFalse(self.cache.exists())
            raise OSError('interrupted')
        with patch('urllib.request.urlopen', return_value=io.BytesIO()), \
                patch('shutil.copyfileobj', side_effect=interrupt):
            with self.assertRaisesRegex(OSError, 'interrupted'):
                exec(self.code, {})
        self.assertEqual(list(self.root.iterdir()), [])
        self.check_install(1)


if __name__ == '__main__':
    unittest.main()
