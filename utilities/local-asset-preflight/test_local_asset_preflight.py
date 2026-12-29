import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import local_asset_preflight as ap


class AssetTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / "site"
        self.root.mkdir()
        (self.root / "pages").mkdir()
        (self.root / "assets").mkdir()
        (self.root / "assets" / "ok.png").write_bytes(b"synthetic-not-an-image")
        (self.root / "assets" / "style.css").write_bytes(b"synthetic")
        self.page = self.root / "pages" / "index.html"

    def tearDown(self):
        self.temp.cleanup()

    def run_html(self, markup):
        self.page.write_text(markup, encoding="utf-8")
        return ap.check(self.root, "pages/index.html")

    def count(self, markup, kind, expected=1):
        code, data = self.run_html(markup)
        self.assertIn("counts", data)
        self.assertEqual(data["counts"][kind], expected)
        self.assertEqual(code, 1 if kind in ("missing", "escape", "unsupported") else 0)
        return data

    def test_existing_img(self):
        self.count('<img src="../assets/ok.png">', "ok")

    def test_stylesheet(self):
        self.count('<link rel="alternate StyleSheet" href="../assets/style.css">', "ok")

    def test_multiple_refs(self):
        d = self.count('<IMG SRC="../assets/ok.png"/><link href="../assets/style.css" rel="stylesheet">', "ok", 2)
        self.assertEqual(d["references"], 2)

    def test_missing(self):
        d = self.count('<img src="../assets/nope.png">', "missing")
        self.assertEqual(d["first_issue"], {"reference_number": 1, "kind": "missing"})

    def test_missing_parent(self):
        self.count('<img src="../absent/nope.png">', "missing")

    def test_absolute_root_policy(self):
        self.count('<img src="/assets/ok.png">', "unsupported")

    def test_escape(self):
        self.count('<img src="../../private">', "escape")

    def test_encoded_escape(self):
        self.count('<img src="%2e%2e/%2e%2e/private">', "escape")

    def test_encoded_space(self):
        (self.root / "assets" / "my pic.png").touch()
        self.count('<img src="../assets/my%20pic.png">', "ok")

    def test_encoded_multibyte(self):
        (self.root / "assets" / "тест.png").touch()
        self.count('<img src="../assets/%D1%82%D0%B5%D1%81%D1%82.png">', "ok")

    def test_raw_unicode(self):
        (self.root / "assets" / "схема.png").touch()
        self.count('<img src="../assets/схема.png">', "ok")

    def test_html_entity(self):
        (self.root / "assets" / "a&b.png").touch()
        self.count('<img src="../assets/a&amp;b.png">', "ok")

    def test_query_fragment(self):
        self.count('<img src="../assets/ok.png?cache=123#fragment">', "ok")

    def test_fragment_only(self):
        self.count('<img src="#local">', "skipped")

    def test_remote_and_data_skipped(self):
        self.count(''.join(f'<img src="{s}">' for s in (
            "http://example.invalid/a", "https://example.invalid/a",
            "//example.invalid/a", "data:image/png;base64,abc",
            "blob:https://example.invalid/id", "mailto:a@example.invalid")), "skipped", 6)

    def test_unknown_scheme(self):
        self.count('<img src="file:///private.txt">', "unsupported")

    def test_javascript_not_executed(self):
        self.count('<img src="javascript:doSomething()">', "unsupported")

    def test_script_comment_ignored(self):
        d = self.count('<script>var x=\'<img src="private">\';</script><!-- <img src="no"> --><img src="../assets/ok.png">', "ok")
        self.assertEqual(d["references"], 1)

    def test_unrelated_elements_ignored(self):
        code,d = self.run_html('<a href="missing">x</a><script src="missing"></script><link rel="icon" href="missing"><img srcset="missing 2x">')
        self.assertEqual(code,0)
        self.assertEqual(d["references"],0)

    def test_duplicate_src(self):
        self.count('<img src="../assets/ok.png" src="../assets/other.png">', "unsupported")

    def test_duplicate_rel_or_missing_href(self):
        self.count('<link rel="stylesheet" rel="alternate" href="../assets/style.css"><link rel="stylesheet">', "unsupported", 2)

    def test_bad_percent(self):
        self.count('<img src="../assets/%QQ.png">', "unsupported")

    def test_bad_encoded_utf8(self):
        self.count('<img src="../assets/%FF.png">', "unsupported")

    def test_encoded_separator(self):
        self.count('<img src="../assets%2fok.png">', "unsupported")

    def test_backslash(self):
        self.count(r'<img src="..\assets\ok.png">', "unsupported")

    def test_nul_encoded(self):
        self.count('<img src="../assets/%00.png">', "unsupported")

    def test_path_ending_directory(self):
        self.count('<img src="../assets/">', "unsupported")

    def test_directory_not_asset(self):
        self.count('<img src="../assets">', "unsupported")

    def test_base_href_fail_closed(self):
        code,d = self.run_html('<base href="https://example.invalid/"><img src="../assets/ok.png">')
        self.assertEqual((code,d), (2,{"ok":False,"code":"base_href_unsupported"}))

    def test_symlink_file_and_parent(self):
        outside = Path(self.temp.name) / "outside"
        outside.mkdir()
        (outside / "a.png").touch()
        (self.root / "assets" / "link.png").symlink_to(outside / "a.png")
        (self.root / "outside").symlink_to(outside, target_is_directory=True)
        self.count('<img src="../assets/link.png"><img src="../outside/a.png">', "unsupported", 2)

    def test_root_symlink_rejected(self):
        alias = Path(self.temp.name) / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        self.page.write_text("<html>")
        code,_ = ap.check(alias,"pages/index.html")
        self.assertEqual(code,2)

    def test_html_symlink_rejected(self):
        self.page.symlink_to(self.root / "assets" / "style.css")
        code,_=ap.check(self.root,"pages/index.html")
        self.assertEqual(code,2)

    def test_html_invalid_utf8(self):
        self.page.write_bytes(b"\xff")
        self.assertEqual(ap.check(self.root,"pages/index.html")[1]["code"],"html_invalid_utf8")

    def test_html_limit(self):
        self.page.write_bytes(b"x"*(ap.MAX_HTML+1))
        self.assertEqual(ap.check(self.root,"pages/index.html")[1]["code"],"html_too_large")

    def test_refs_limit(self):
        code,d=self.run_html('<img src="#x">'*(ap.MAX_REFS+1))
        self.assertEqual(code,2)
        self.assertEqual(d["code"],"too_many_references")

    def test_root_relative_html_only(self):
        self.assertEqual(ap.check(self.root,str(self.page))[1]["code"],"invalid_html_path")
        self.assertEqual(ap.check(self.root,"../outside.html")[1]["code"],"invalid_html_path")

    def test_fifo_html_not_opened(self):
        os.mkfifo(self.page)
        self.assertEqual(ap.check(self.root,"pages/index.html")[1]["code"],"html_not_regular")

    def test_fifo_asset_not_opened(self):
        os.mkfifo(self.root/"assets"/"pipe")
        self.count('<img src="../assets/pipe">',"unsupported")

    def test_no_asset_open(self):
        self.page.write_text('<img src="../assets/ok.png">')
        real_open = ap.os.open
        def guarded(path,*args,**kwargs):
            if str(path).endswith("ok.png"):
                raise AssertionError("asset content was opened")
            return real_open(path,*args,**kwargs)
        # Keep capability check against the actual platform open function.
        with patch.object(ap.os,"open",side_effect=guarded) as mock:
            with patch.object(ap,"_dirflags",return_value=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW):
                code,d=ap.check(self.root,"pages/index.html")
        self.assertEqual(code,0)
        self.assertEqual(d["counts"]["ok"],1)

    def test_redacted_no_changes(self):
        secret="private-filename-secret.png"
        self.page.write_text(f'<img src="{secret}">')
        before=self.page.read_bytes()
        code,d=ap.check(self.root,"pages/index.html")
        self.assertEqual(code,1)
        self.assertNotIn(secret,json.dumps(d))
        self.assertNotIn(str(self.root),json.dumps(d))
        self.assertEqual(self.page.read_bytes(),before)
        self.assertEqual((self.root/"assets"/"ok.png").read_bytes(),b"synthetic-not-an-image")

    def test_malformed_markup_parser_error_redacted(self):
        with patch.object(ap.AssetParser,"feed",side_effect=AssertionError("bogus-private-text")):
            code,d=self.run_html("<![bogus-declaration]>")
        self.assertEqual(code,2)
        self.assertEqual(d["code"],"html_parser_error")
        self.assertNotIn("bogus",json.dumps(d))

    def test_no_network(self):
        with patch("socket.socket",side_effect=AssertionError("network attempted")):
            code,d=self.run_html('<img src="https://example.invalid/a"><img src="../assets/ok.png">')
        self.assertEqual(code,0)
        self.assertEqual(d["counts"]["skipped"],1)
        self.assertEqual(d["counts"]["ok"],1)

    def test_cli_malformed_redacted(self):
        out=io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit) as cm:
            ap.main(["--not-a-flag","secret"])
        self.assertEqual(cm.exception.code,2)
        self.assertNotIn("secret",out.getvalue())
        self.assertEqual(json.loads(out.getvalue())["code"],"invalid_arguments")


if __name__ == "__main__":
    unittest.main()
