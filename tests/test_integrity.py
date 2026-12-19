import base64
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
import zlib

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"scripts"))
from check_integrity import normalized, digest, git_blob_sha1, scopes
from check_visual import compare, metrics, sample, SAMPLE_SIZE


class IntegrityTests(unittest.TestCase):
    def test_normalization_preserves_words_and_accents(self):
        self.assertEqual(normalized("  Não\n há\tcontato. "), "Não há contato.")
        self.assertNotEqual(digest(normalized("Não há contato.")), digest(normalized("Nao há contato.")))

    def test_article_notice_excluded_not_original_text(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"Intro.html"
            p.write_text('<main><article id="Intro"><p class="archive-message">New notice.</p><h1>Title</h1>\n<p>Original <b>words</b>.</p></article></main>', encoding="utf-8")
            self.assertEqual(scopes(p), {"article:Intro":"Title Original words."})

    def test_git_blob_identity(self):
        self.assertEqual(git_blob_sha1(b"hello\n"), "ce013625030ba8dba906f756967f9e9ca394464a")


class VisualTests(unittest.TestCase):
    def test_identical_and_large_change(self):
        self.assertEqual(metrics(bytes([0]*12),bytes([0]*12)), (0.0,0.0))
        self.assertEqual(metrics(bytes([0]*12),bytes([255]*12)), (255.0,1.0))

    def test_comparison_rejects_missing_and_changed_screenshots(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            p=root/"page.png"
            Image.new("RGB",(100,100),"white").save(p)
            size, pixels=sample(p)
            record={"size":list(size),"rgb_zlib_base64":base64.b64encode(zlib.compress(pixels)).decode()}
            baseline={"sample_size":list(SAMPLE_SIZE),"screenshots":{"page.png":record}}
            self.assertNotIn("error",compare(root,baseline)[0])
            Image.new("RGB",(100,100),"black").save(p)
            self.assertIn("error",compare(root,baseline)[0])
            p.unlink()
            self.assertIn("error",compare(root,baseline)[0])


if __name__ == "__main__":
    unittest.main()
