"""Focused tests for bounded PDF/DOCX/TXT extraction and structured parsing."""
import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from resume_extract import ExtractError, extract_text  # noqa: E402
from resume_parser import parse_resume  # noqa: E402


class ResumeTests(unittest.TestCase):
    def test_txt_and_structured_fields(self):
        text = """Aarav Sharma\naarav@example.com\n+Education\nB.Tech in Computer Science, IIT Bombay, 2023\nCGPA: 8.7/10\nExperience\nSoftware Engineering Intern | Acme Labs | Jun 2024 - Aug 2024\n- Built a Python API\nSkills\nPython, React, Docker\nInterests\nFintech, AI\n"""
        result = extract_text(text.encode(), "resume.txt")
        profile = parse_resume(result["text"])
        self.assertEqual(result["format"], "txt")
        self.assertEqual(profile["email"], "aarav@example.com")
        self.assertEqual(profile["education"][0]["institution"], "IIT Bombay")
        self.assertTrue(profile["experience"])
        self.assertIn("python", profile["skills"])

    def test_projects_are_separate_from_employment(self):
        profile = parse_resume("""Aarav Sharma
PROJECTS
UPI Expense Parser
- Built a Python parser for transaction data
""")
        self.assertEqual(profile["experience"], [])
        self.assertEqual(profile["projects"][0]["name"], "UPI Expense Parser")
        self.assertIn("python", profile["projects"][0]["technologies"])

    def test_docx_multisection(self):
        from docx import Document

        doc = Document()
        doc.add_paragraph("Aarav Sharma")
        doc.add_paragraph("aarav@example.com")
        doc.add_paragraph("EDUCATION")
        doc.add_paragraph("B.Tech Computer Science, IIT Bombay, 2023")
        doc.add_paragraph("SKILLS")
        doc.add_paragraph("Python, React")
        stream = io.BytesIO()
        doc.save(stream)
        result = extract_text(stream.getvalue(), "resume.docx")
        self.assertEqual(result["format"], "docx")
        self.assertIn("IIT Bombay", result["text"])

    def test_pdf_multiple_pages(self):
        import pymupdf

        doc = pymupdf.open()
        doc.new_page().insert_text((72, 72), "Aarav Sharma\naarav@example.com")
        doc.new_page().insert_text((72, 72), "SKILLS\nPython, Docker")
        raw = doc.tobytes()
        doc.close()
        result = extract_text(raw, "resume.pdf")
        self.assertEqual(result["pages"], 2)
        self.assertIn("Docker", result["text"])

    def test_empty_corrupt_and_mismatched_files_are_rejected(self):
        with self.assertRaisesRegex(ExtractError, "empty"):
            extract_text(b"", "resume.txt")
        with self.assertRaisesRegex(ExtractError, "valid PDF"):
            extract_text(b"plain text", "resume.pdf")
        with self.assertRaisesRegex(ExtractError, "DOCX"):
            extract_text(b"PK\x03\x04not-a-docx", "resume.docx")
        with self.assertRaisesRegex(ExtractError, "MIME|Unsupported"):
            extract_text(b"hello", "resume.exe")


if __name__ == "__main__":
    unittest.main()
