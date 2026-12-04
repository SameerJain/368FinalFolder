"""Convert report.md to report.pdf for the UBLearns submission.

Requires: pip install fpdf2 (not in requirements.txt — only needed for this).
Usage: python make_pdf.py [input.md] [output.pdf]
Defaults: report.md -> report.pdf

Plain fpdf2 output (no extra system tools needed). Markdown image lines
like `![Main form](shots/form.png)` are embedded if the file exists;
otherwise a labeled placeholder box is printed so nothing silently drops.
Add screenshots to report.md section 5 as image lines before converting.
"""

import re
import sys
from pathlib import Path

from fpdf import FPDF

TITLE = "AI-Powered Resume Reviewer — Technical Project Report (CSE 368)"


class Report(FPDF):
    def header(self):
        if self.page_no() == 1:
            return
        self.set_font(getattr(self, "font_family", "Helvetica"), "I", 8)
        self.set_text_color(120)
        self.cell(0, 8, TITLE, align="C", new_x="LMARGIN", new_y="NEXT")
        self.ln(2)

    def footer(self):
        self.set_y(-15)
        self.set_font(getattr(self, "font_family", "Helvetica"), "", 8)
        self.set_text_color(120)
        self.cell(0, 10, f"Page {self.page_no()}/{{nb}}", align="C")


def unicode_font(pdf):
    """Register a Unicode TTF so em-dashes etc. don't crash core fonts."""
    for regular, bold, italic in [
        ("DejaVuSans.ttf", "DejaVuSans-Bold.ttf", "DejaVuSans-Oblique.ttf"),
        ("arial.ttf", "arialbd.ttf", "ariali.ttf"),
    ]:
        for folder in ("/usr/share/fonts/truetype/dejavu", "C:/Windows/Fonts"):
            base = Path(folder)
            if (base / regular).exists() and (base / bold).exists():
                pdf.add_font("body", "", base / regular)
                pdf.add_font("body", "B", base / bold)
                if (base / italic).exists():
                    pdf.add_font("body", "I", base / italic)
                else:
                    pdf.add_font("body", "I", base / regular)
                return "body"
    return "Helvetica"  # last resort: may fail on non-latin-1 chars


def write_pdf(text, path):
    pdf = Report()
    pdf.alias_nb_pages()
    pdf.set_auto_page_break(True, 20)
    font = unicode_font(pdf)
    pdf.font_family = font
    pdf.add_page()
    pdf.set_font(font, "B", 18)
    pdf.multi_cell(0, 10, TITLE, new_x="LMARGIN", new_y="NEXT")
    pdf.set_font(font, "", 11)
    pdf.set_text_color(100)
    pdf.cell(0, 8, "Fall 2026 — team of three. Generated from report.md.", new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(0)
    pdf.ln(4)

    in_code = False
    for line in text.splitlines():
        s = line.rstrip()
        if s.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            pdf.set_font(font, "", 8)
            pdf.set_fill_color(245)
            pdf.multi_cell(0, 4.5, s or " ", fill=True, new_x="LMARGIN", new_y="NEXT")
            continue
        if s.startswith("# "):
            pdf.set_font(font, "B", 15)
            pdf.ln(2)
            pdf.multi_cell(0, 8, s[2:], new_x="LMARGIN", new_y="NEXT")
        elif s.startswith("## "):
            pdf.set_font(font, "B", 12)
            pdf.ln(2)
            pdf.multi_cell(0, 7, s[3:], new_x="LMARGIN", new_y="NEXT")
        elif re.match(r"^(\-|\d+\.)\s", s.strip()):
            pdf.set_font(font, "", 11)
            pdf.multi_cell(0, 6.5, "  " + s.strip(), new_x="LMARGIN", new_y="NEXT")
        elif s.strip().startswith("|"):
            pdf.set_font(font, "", 7.5)
            pdf.multi_cell(0, 4.5, s.strip(), new_x="LMARGIN", new_y="NEXT")
        elif m := re.match(r"!\[(.*)\]\((.*)\)", s.strip()):
            alt, img = m.group(1), m.group(2)
            if Path(img).exists():
                pdf.ln(2)
                pdf.image(img, w=170)
                pdf.set_font(font, "I", 9)
                pdf.multi_cell(0, 5, alt, new_x="LMARGIN", new_y="NEXT")
            else:
                pdf.set_font(font, "B", 10)
                pdf.set_draw_color(180)
                y = pdf.get_y() + 1
                pdf.rect(10, y, 190, 22)
                pdf.set_xy(12, y + 4)
                pdf.multi_cell(186, 5, f"[SCREENSHOT NEEDED: {alt} -> {img}]", new_x="LMARGIN", new_y="NEXT")
                pdf.set_y(y + 24)
        elif not s.strip():
            pdf.ln(2)
        else:
            pdf.set_font(font, "", 11)
            pdf.multi_cell(0, 5.5, s, new_x="LMARGIN", new_y="NEXT")
    pdf.output(path)
    print(f"Wrote {path} ({pdf.page_no()} pages)")


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "report.md"
    dst = sys.argv[2] if len(sys.argv) > 2 else "report.pdf"
    with open(src, encoding="utf-8") as f:
        write_pdf(f.read(), dst)
