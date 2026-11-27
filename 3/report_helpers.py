"""Small helpers shared by the two report builders."""
import pandas as pd
from docx import Document
from docx.shared import Pt, Inches


class Report:
    def __init__(self, title, subtitle):
        self.doc = Document()
        st = self.doc.styles["Normal"]; st.font.name = "Calibri"; st.font.size = Pt(11)
        for s in self.doc.sections:
            s.left_margin = s.right_margin = Inches(0.9)
        self.doc.add_heading(title, 0); self.doc.add_paragraph(subtitle)

    def h(self, text, level=1): self.doc.add_heading(text, level)
    def p(self, text): self.doc.add_paragraph(text)

    def bullets(self, items):
        for i in items: self.doc.add_paragraph(i, style="List Bullet")

    def eq(self, text):
        r = self.doc.add_paragraph().add_run(text); r.font.name = "Consolas"; r.font.size = Pt(9)

    def fig(self, path, caption, width=6.2):
        self.doc.add_picture(path, width=Inches(width)); self.doc.add_paragraph(caption).runs[0].italic = True

    def table(self, df, digits=3, size=8.5):
        if isinstance(df, str): df = pd.read_csv(df)
        t = self.doc.add_table(rows=1, cols=len(df.columns)); t.style = "Light Grid Accent 1"
        for i, c in enumerate(df.columns): t.rows[0].cells[i].text = str(c)
        for row in df.itertuples(index=False):
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].text = f"{v:.{digits}f}" if isinstance(v, float) else str(v)
        for r in t.rows:
            for c in r.cells:
                for par in c.paragraphs:
                    for run in par.runs: run.font.size = Pt(size)
        self.doc.add_paragraph("")

    def save(self, path): self.doc.save(path)
