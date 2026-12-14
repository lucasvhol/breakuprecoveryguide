import io
import sys
import unittest
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import recover_archive as r

class RecoveryTests(unittest.TestCase):
    def test_capture_identity(self):
        u = "http://www.breakuprecoveryguide.com/Comments_es?page=2"
        ts, _ = r.replay_identity("https://web.archive.org/web/20180516031144id_/" + u, u)
        self.assertEqual(ts, "20180516031144")
        with self.assertRaises(ValueError):
            r.replay_identity("https://web.archive.org/web/20180516031144/" + u.replace("page=2","page=1"), u)
    def test_reject_html_masquerading_as_image(self):
        with self.assertRaises((ValueError, OSError)):
            r.verify_image(b"<html>Error</html>", "image/jpeg")
    def test_valid_image(self):
        f = io.BytesIO()
        Image.new("RGB", (20, 15)).save(f, format="JPEG")
        self.assertEqual(r.verify_image(f.getvalue(), "image/jpeg"), ("JPEG", (20, 15)))
    def test_only_public_comments(self):
        raw = b'<article id="Comments"><h4>Comentarios (pagina 2 de 32)</h4><div class="comment"><div class="commenterID">Example</div><div class="commentText"><p>Example text.</p><script>bad()</script></div></div></article><form><textarea>private</textarea></form>'
        label, records = r.public_comments(raw, "text/html", "es")
        self.assertIn("2", label)
        self.assertEqual(records[0]["text"], "Example text.")
        self.assertNotIn("private", str(records))
        self.assertNotIn("bad()", str(records))
    def test_reject_dynamic_shell(self):
        with self.assertRaises(ValueError):
            r.public_comments(b"<html><body>Shell</body></html>", "text/html", "en")

if __name__ == "__main__":
    unittest.main()
