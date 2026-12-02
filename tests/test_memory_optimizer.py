import tempfile
import unittest
from pathlib import Path

from memory_optimizer import _clean_document_text, scan_path, write_memory


class ScanPathTests(unittest.TestCase):
    def test_scans_text_and_omits_binary_and_excluded_directories(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            (root / "src").mkdir()
            (root / ".hidden").mkdir()
            (root / "node_modules").mkdir()
            (root / "src" / "module.py").write_text(
                "import os\n\nclass Example:\n    def run(self):\n        pass\n",
                encoding="utf-8",
            )
            (root / "notes.md").write_text("# Notes\nSome text.\n", encoding="utf-8")
            (root / "image.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00binary")
            (root / ".hidden" / "secret.txt").write_text("hidden", encoding="utf-8")
            (root / "node_modules" / "dependency.js").write_text(
                "export function dependency() {}", encoding="utf-8"
            )

            result = scan_path(root)

            self.assertEqual(
                [record.path for record in result.records],
                ["notes.md", "src/module.py"],
            )
            python_record = result.records[1]
            self.assertEqual(python_record.references, ("import os",))
            self.assertEqual(
                python_record.symbols,
                ("class Example:", "def run(self):"),
            )

    def test_omits_existing_output_from_scan(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "source.txt"
            output = root / "MemoriaOptimizada.md"
            source.write_text("source data", encoding="utf-8")
            output.write_text("previous output", encoding="utf-8")

            result = scan_path(root, output)

            self.assertEqual([record.path for record in result.records], ["source.txt"])

    def test_write_memory_replaces_existing_output_with_structured_markdown(self) -> None:
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "README.md"
            output = root / "MemoriaOptimizada.md"
            source.write_text("# Project\nUseful content.\n", encoding="utf-8")
            output.write_text("old output", encoding="utf-8")

            result = write_memory(source, output)
            markdown = output.read_text(encoding="utf-8")

            self.assertIn(f"Fecha de generación: {result.generated_at}", markdown)
            self.assertIn("Archivo: README.md", markdown)
            self.assertIn("Project\nUseful content.", markdown)
            self.assertNotIn("\n- ", markdown)
            self.assertNotIn("old output", markdown)

    def test_cleans_document_formatting_but_preserves_fenced_code(self) -> None:
        original = (
            "# Title\n\n"
            "- **First item**\n"
            "- [Second](https://example.test)\n"
            "Text   with   extra spaces.\n\n"
            "```py\nprint(\"**keep**\")\n```\n"
        )

        cleaned = _clean_document_text("guide.md", original)

        self.assertEqual(
            cleaned,
            "Title\n\n"
            "First item\n"
            "Second (https://example.test)\n"
            "Text with extra spaces.\n\n"
            "```py\nprint(\"**keep**\")\n```",
        )

    def test_cleans_text_bullets_and_redundant_whitespace(self) -> None:
        original = "Overview   text\n\n- first   detail\n  2. second detail\n"

        cleaned = _clean_document_text("notes.txt", original)

        self.assertEqual(
            cleaned,
            "Overview text\n\nfirst detail\nsecond detail",
        )

    def test_does_not_clean_source_code(self) -> None:
        code = "def f(x):\n    return x * 2\n"

        self.assertEqual(_clean_document_text("module.py", code), code)


if __name__ == "__main__":
    unittest.main()
