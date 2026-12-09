"""Quick checks for the form, uploads, the no-LLM fallback and reply cleanup.

    python -m unittest test_app

Ollama is mocked out, so these run in a second without it.
"""

import html
import io
import json
import re
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

import docx

import file_reader
import llm
import reviewer
from app import MAX_UPLOAD_MB, app

HERE = Path(__file__).resolve().parent
OLLAMA_DOWN = patch("reviewer.generate_json", side_effect=urllib.error.URLError("down"))


class AppTest(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()

    def post(self, **fields):
        return self.client.post("/", data=fields, content_type="multipart/form-data").get_data(as_text=True)

    def test_form_loads(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn("Review resume", page)
        self.assertNotIn("Improve a section", page)

    @OLLAMA_DOWN
    def test_improve_form_shows_after_review(self, _mock):
        page = self.post(resume_text="Python and Flask on Linux.", job_text="Need Python and Docker.")
        self.assertIn("Improve a section", page)
        self.assertIn("Rewrite section", page)

    @OLLAMA_DOWN
    def test_improve_fallback_without_ollama(self, _mock):
        page = self.client.post(
            "/improve",
            data={
                "resume_text": "Python and Flask on Linux.",
                "job_text": "Need Python and Docker.",
                "model": "qwen3:4b",
                "section": "Skills",
            },
        ).get_data(as_text=True)
        self.assertIn("Rewritten Skills", page)
        self.assertIn("No LLM", page)
        self.assertIn("Could not reach Ollama", page)
        self.assertIn("docker", page.lower())

    def test_upload_limit_is_shown(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertEqual(page.count(f"up to {MAX_UPLOAD_MB} MB total"), 2)
        self.assertIn(f'data-max-upload-mb="{MAX_UPLOAD_MB}"', page)

    @OLLAMA_DOWN
    def test_review_has_clear_results_control(self, _mock):
        page = self.post(resume_text="Python and Flask.", job_text="Need Python.")
        self.assertIn('data-clear-section="results"', page)
        self.assertIn("Clear results", page)
        self.assertNotIn('data-clear-section="improve"', page)
        self.assertIn('name="review_json"', page)

    @OLLAMA_DOWN
    def test_review_survives_a_rewrite_round_trip(self, _mock):
        page = self.post(resume_text="Python and Flask.", job_text="Need Python and Docker.")
        match = re.search(r'name="review_json" value="([^"]*)"', page)
        self.assertIsNotNone(match)
        review_json = html.unescape(match.group(1))
        rewritten = self.client.post(
            "/improve",
            data={
                "resume_text": "Python and Flask.",
                "job_text": "Need Python and Docker.",
                "model": "qwen3:4b",
                "section": "Skills",
                "review_json": review_json,
            },
        ).get_data(as_text=True)
        self.assertIn("Match score", rewritten)
        self.assertIn("Rewritten Skills", rewritten)

    @OLLAMA_DOWN
    def test_rewrite_has_clear_control_and_keeps_the_form(self, _mock):
        page = self.client.post(
            "/improve",
            data={
                "resume_text": "Python and Flask.",
                "job_text": "Need Python.",
                "model": "qwen3:4b",
                "section": "Skills",
            },
        ).get_data(as_text=True)
        self.assertIn('data-clear-section="rewrite"', page)
        self.assertIn("Clear rewrite", page)
        self.assertIn("Rewrite section", page)

    def test_clear_buttons_are_present(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertIn('data-clear-for="resume_text"', page)
        self.assertIn('data-clear-for="job_text"', page)

    def test_textareas_are_capped_at_the_character_limit(self):
        page = self.client.get("/").get_data(as_text=True)
        self.assertEqual(page.count(f'maxlength="{file_reader.MAX_CHARS}"'), 2)

    def test_both_inputs_required(self):
        page = self.post(resume_text="Python developer", job_text="")
        self.assertIn("Please provide both", page)

    def test_bad_upload_shows_error_and_keeps_pasted_text(self):
        page = self.post(
            resume_text="",
            job_text="Need Python and SQL",
            resume_file=(io.BytesIO(b"x"), "resume.png"),
        )
        self.assertIn("resume.png is not a .txt, .pdf or .docx file.", page)
        self.assertIn("Need Python and SQL", page)

    @OLLAMA_DOWN
    def test_txt_upload_falls_back_to_keywords(self, _mock):
        page = self.post(
            resume_text="",
            job_text="We want Python, SQL and Docker.",
            resume_file=(io.BytesIO("I know Python and SQL.".encode()), "resume.txt"),
        )
        self.assertIn("Keyword draft (no LLM)", page)
        self.assertIn("Could not reach Ollama", page)
        self.assertIn('<meter min="0" max="100" value="67"', page)

    @OLLAMA_DOWN
    def test_long_input_warns_and_keeps_text_clean(self, _mock):
        page = self.post(resume_text="x" * (file_reader.MAX_CHARS + 500), job_text="Need Python.")
        self.assertIn("longer than 12,000 characters", page)
        self.assertNotIn("[Cut to the first", page)

    @OLLAMA_DOWN
    def test_docx_table_text_is_read(self, _mock):
        document = docx.Document()
        document.add_paragraph("Jane Doe")
        document.add_table(rows=1, cols=1).cell(0, 0).text = "Skills: Flask"
        buffer = io.BytesIO()
        document.save(buffer)
        buffer.seek(0)
        page = self.post(job_text="Flask developer", resume_text="", resume_file=(buffer, "resume.docx"))
        self.assertIn("Skills: Flask", page)


class FileReaderTest(unittest.TestCase):
    def test_short_text_is_not_cut(self):
        self.assertEqual(file_reader.clip_text("hello"), ("hello", False))

    def test_long_text_is_cut_and_reported(self):
        text, cut = file_reader.clip_text("x" * (file_reader.MAX_CHARS + 5))
        self.assertTrue(cut)
        self.assertEqual(len(text), file_reader.MAX_CHARS)


class LlmTest(unittest.TestCase):
    def test_pasted_and_uploaded_text_reach_the_model_the_same_way(self):
        with patch("llm.urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = b'{"response": "{}"}'
            llm.generate_json("qwen3:4b", "system", "line one\r\nline two", {})
        sent = json.loads(urlopen.call_args.args[0].data)
        self.assertEqual(sent["prompt"], "line one\nline two")


class ReviewerTest(unittest.TestCase):
    def test_skills_are_checked_against_the_resume(self):
        reply = {
            "matching_skills": [
                {"skill": "Python", "evidence": "python, and SQL"},    # really on the resume
                {"skill": "TypeScript", "evidence": "TypeScript apps"},  # made up
                {"skill": "Code review", "evidence": "Shipped them"},     # real quote, unrelated
                {"skill": "SQL", "evidence": "SQL tools"},                # "sql" is part of the quote
                "not an object",
            ],
            "missing_skills": ["Docker", "AWS", "python", "TypeScript"],  # Docker is on the resume
            "keywords": ["Docker", "Kubernetes"],
            "match_score": "250",
        }
        resume = "I build Python and SQL tools.\nShipped them with Docker."
        with patch("reviewer.generate_json", return_value=reply):
            result = reviewer.analyze_resume(resume, "job")
        self.assertTrue(result["llm_used"])
        self.assertEqual(result["matching_skills"], [
            {"skill": "Python", "evidence": "python, and SQL"},
            {"skill": "SQL", "evidence": "SQL tools"},
            {"skill": "Docker", "evidence": "Docker"},
        ])
        self.assertEqual(result["missing_skills"], ["AWS", "TypeScript", "Code review"])
        self.assertEqual(result["keywords"], ["Kubernetes"])
        self.assertEqual(result["match_score"], 100)
        self.assertEqual(result["overall"], "")

    def test_short_skill_names_match_whole_words(self):
        self.assertFalse(reviewer._mentions("Google Docs", "Go"))
        self.assertTrue(reviewer._mentions("wrote Go services", "Go"))

    def test_real_model_mistakes_are_caught(self):
        # What qwen3:4b actually returned for the sample pair: real quotes, wrong skills.
        resume = (HERE / "samples" / "sample_resume.txt").read_text(encoding="utf-8")
        reply = {"matching_skills": [
            {"skill": "Python", "evidence": "Red Hat Enterprise Linux installation and hardening"},
            {"skill": "Code review", "evidence": "Supervised 5 external computer consultants and vendors"},
        ], "missing_skills": ["AWS"]}
        with patch("reviewer.generate_json", return_value=reply):
            result = reviewer.analyze_resume(resume, "job")
        self.assertEqual(result["matching_skills"], [])
        self.assertEqual(result["missing_skills"], ["AWS", "Python", "Code review"])

    def test_rewrite_warns_about_skills_and_numbers_not_on_the_resume(self):
        reply = {"improved": "Built Flask apps in Python with Docker for 500 users on 200 TB over 3.6 years.",
                 "why": "Reworded.", "keywords": []}
        form = {"resume_text": "Built Python Flask apps for 300 users on 200TB of storage. GPA 3.6",
                "job_text": "Need Docker.", "section": "Skills"}
        with patch("reviewer.generate_json", return_value=reply):
            page = app.test_client().post("/improve", data=form).get_data(as_text=True)
        self.assertIn("docker, 500, which the resume does not", page)


if __name__ == "__main__":
    unittest.main()
