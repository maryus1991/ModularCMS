import os
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from PIL import Image

from config.settings import _load_env_file

from .path import UploadPath
from .sanitizer import is_safe_url, sanitize_html, sanitize_url, validate_svg_xml
from .validators import validate_image_content


class SanitizerTests(SimpleTestCase):
    def test_is_safe_url_blocks_dangerous_schemes_and_confusion(self):
        for bad in (
            "javascript:alert(1)",
            "JAVASCRIPT:alert(1)",
            "vbscript:msgbox(1)",
            "data:text/html,<script>alert(1)</script>",
            "//evil.example/path",
            "https://example.com\nX-Injected: 1",
            "https://example.com\\evil",
            "https://",
        ):
            self.assertFalse(is_safe_url(bad), f"Expected unsafe: {bad!r}")

        for good in (
            "https://example.com/path",
            "http://example.com",
            "/departments/1",
            "#section",
        ):
            self.assertTrue(is_safe_url(good), f"Expected safe: {good!r}")

        self.assertEqual(sanitize_url("javascript:alert(1)", fallback="#"), "#")
        self.assertFalse(is_safe_url("mailto:a@b.com", allow_mailto_tel=False))
        self.assertTrue(is_safe_url("mailto:a@b.com", allow_mailto_tel=True))

    def test_sanitize_html_strips_scripts_and_event_handlers(self):
        dirty = (
            '<div class="cms-callout" onclick="alert(1)">'
            '<p>Safe <strong>text</strong></p>'
            '<script>alert("xss")</script>'
            '<img src="x" onerror="alert(2)">'
            '<a href="javascript:alert(3)">bad</a>'
            '<a href="https://example.com">good</a>'
            '</div>'
        )
        cleaned = sanitize_html(dirty)
        self.assertIn("Safe <strong>text</strong>", cleaned)
        self.assertIn('href="https://example.com"', cleaned)
        self.assertIn('rel="noopener noreferrer"', cleaned)
        self.assertNotIn("<script", cleaned.lower())
        self.assertNotIn("onclick", cleaned.lower())
        self.assertNotIn("onerror", cleaned.lower())
        self.assertNotIn("javascript:", cleaned.lower())

    def test_validate_svg_xml_rejects_active_content_and_xxe(self):
        self.assertIsNone(
            validate_svg_xml('<svg viewBox="0 0 24 24"><path d="M0 0h24v24H0z"/></svg>')
        )
        for bad_svg in (
            '<!DOCTYPE svg [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><svg>&xxe;</svg>',
            '<svg><script>alert(1)</script></svg>',
            '<svg><foreignObject><div>hi</div></foreignObject></svg>',
            '<svg onload="alert(1)"></svg>',
            '<svg><use href="https://evil.example/x.svg#a"/></svg>',
            '<svg><rect style="fill:url(https://evil.example/x)"/></svg>',
            '<div>not svg</div>',
        ):
            self.assertIsNotNone(validate_svg_xml(bad_svg), f"Expected rejection: {bad_svg!r}")


class UploadPathAndValidatorTests(SimpleTestCase):
    def test_upload_path_sanitizes_traversal_double_slashes_and_randomizes(self):
        builder = UploadPath("form/answers/")
        path1 = builder(None, "../../etc/passwd.pdf")
        path2 = builder(None, "../../etc/passwd.pdf")
        self.assertNotIn("..", path1)
        self.assertNotIn("//", path1)
        self.assertTrue(path1.startswith("form/answers/"))
        self.assertTrue(path1.endswith("_passwd.pdf"))
        self.assertNotEqual(path1, path2)

    def test_validate_image_content_accepts_real_png_and_rejects_spoof(self):
        buf = BytesIO()
        Image.new("RGB", (4, 4), color="red").save(buf, format="PNG")
        valid_png = SimpleUploadedFile("ok.png", buf.getvalue(), content_type="image/png")
        validate_image_content(valid_png)

        fake_png = SimpleUploadedFile("bad.png", b"<script>alert(1)</script>", content_type="image/png")
        with self.assertRaises(ValidationError):
            validate_image_content(fake_png)


class EnvFileLoaderTests(SimpleTestCase):
    def test_load_env_file_parses_values_without_overriding_environ(self):
        env_content = "\ufeff" + "\n".join(
            [
                "# comment",
                "",
                "EXISTING_VAR=from_file",
                "EMPTY_EXISTING=from_file",
                "PLAIN_VAR=hello",
                "export EXPORTED_VAR=world",
                "INLINE_COMMENT=value # trailing comment",
                "HASH_IN_VALUE=abc#123",
                'DOUBLE_QUOTED="a \\"quoted\\" # value\\nline2\\\\end"',
                "SINGLE_QUOTED='raw \\\"value\\\" # keep'",
                "QUOTED_WITH_COMMENT=\"ok\" # comment",
                "QUOTED_HASH_COMMENT=\"ok\"#comment",
                "EMPTY_VAR=",
                "URL_WITH_EQUALS=postgresql://u:p@127.0.0.1:5432/db?sslmode=require",
                "PERSIAN_VAR=سلام دنیا",
                "LINE_WITHOUT_EQUALS",
                "export_PREFIX_KEY=kept",
            ]
        )
        with TemporaryDirectory() as tmp:
            env_path = Path(tmp) / ".envs"
            env_path.write_text(env_content, encoding="utf-8")
            with patch.dict(
                os.environ,
                {"EXISTING_VAR": "from_os", "EMPTY_EXISTING": ""},
                clear=True,
            ):
                _load_env_file(env_path)
                self.assertEqual(os.environ["EXISTING_VAR"], "from_os")
                self.assertEqual(os.environ["EMPTY_EXISTING"], "")
                self.assertEqual(os.environ["PLAIN_VAR"], "hello")
                self.assertEqual(os.environ["EXPORTED_VAR"], "world")
                self.assertEqual(os.environ["INLINE_COMMENT"], "value")
                self.assertEqual(os.environ["HASH_IN_VALUE"], "abc#123")
                self.assertEqual(
                    os.environ["DOUBLE_QUOTED"], 'a "quoted" # value\nline2\\end'
                )
                self.assertEqual(os.environ["SINGLE_QUOTED"], 'raw \\"value\\" # keep')
                self.assertEqual(os.environ["QUOTED_WITH_COMMENT"], "ok")
                self.assertEqual(os.environ["QUOTED_HASH_COMMENT"], "ok")
                self.assertEqual(os.environ["EMPTY_VAR"], "")
                self.assertEqual(
                    os.environ["URL_WITH_EQUALS"],
                    "postgresql://u:p@127.0.0.1:5432/db?sslmode=require",
                )
                self.assertEqual(os.environ["PERSIAN_VAR"], "سلام دنیا")
                self.assertEqual(os.environ["export_PREFIX_KEY"], "kept")
                self.assertNotIn("LINE_WITHOUT_EQUALS", os.environ)

    def test_load_env_file_ignores_missing_file(self):
        with TemporaryDirectory() as tmp:
            _load_env_file(Path(tmp) / ".envs")

    def test_load_env_file_rejects_malformed_lines_without_leaking_values(self):
        cases = (
            'SECRET_KEY="supersecret-unterminated',
            'SECRET_KEY="supersecret"extra',
            "1INVALID=supersecret",
        )
        with TemporaryDirectory() as tmp:
            env_path = Path(tmp) / ".envs"
            for content in cases:
                env_path.write_text(content, encoding="utf-8")
                with patch.dict(os.environ, {}, clear=True):
                    with self.assertRaises(ImproperlyConfigured) as ctx:
                        _load_env_file(env_path)
                    self.assertNotIn("supersecret", str(ctx.exception))
