"""Builds the two files in handin/: the 500-word summary and the presentation slides.  Run: python build_handin.py"""
from docx import Document
from docx.shared import Pt as DPt, Inches as DInches
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR

TITLE = "Summary of \"Global prediction of extreme floods in ungauged watersheds\""
CITATION = ("Nearing, G., Cohen, D., Dube, V., Gauch, M., Gilon, O., Harrigan, S., Hassidim, A., Klotz, D., Kratzert, F., Metzger, A., "
            "Nevo, S., Pappenberger, F., Prudhomme, C., Shalev, G., Shenzis, S., Tekalign, T. Y., Weitzner, D. and Matias, Y. (2024). "
            "Global prediction of extreme floods in ungauged watersheds. Nature, 627, 559-563. https://doi.org/10.1038/s41586-024-07145-1")

BODY = [
    ("Background and aim",
     "Floods affect developing countries disproportionately, yet many of their rivers lack gauges that measure streamflow. Conventional hydrological models usually need long local records for calibration, which makes forecasting in ungauged watersheds difficult. Nearing and colleagues asked whether artificial intelligence (AI), trained on open public datasets, could provide reliable forecasts of extreme river events across the world, and how it compares with the Global Flood Awareness System (GloFAS), a leading operational global system."),
    ("Data and method",
     "This is a multivariate time series forecasting problem. The model uses Long Short-Term Memory (LSTM) neural networks to predict daily river flow up to seven days ahead. One LSTM reads the previous 365 days of weather information and a second processes weather forecasts. Inputs also describe each basin's physical characteristics. Past streamflow is not an input. For each day, the model estimates a probability distribution; reported results average the medians from three separately trained models.\n"
     "Training and testing used 5,680 gauges, with evaluation data covering 1984 to 2021. In cross-validation, test predictions came from gauges and periods excluded from training, imitating ungauged locations and preventing information leakage. Events were defined by return periods: for example, a five-year event has a flow level expected, on average, once in five years. The authors measured precision (how many predicted events happened), recall (how many actual events were detected) and F1, which combines both. Paired Wilcoxon tests assessed differences."),
    ("Findings",
     "For same-day predictions (nowcasts), the AI model beat GloFAS at 70% of gauges for two-year events and 60% for five-year events. Its average precision and recall were higher at all tested return periods. Crucially, AI forecasts up to five days ahead were better than, or not statistically different from, GloFAS nowcasts for one-, two- and five-year events. Its five-year-event performance also matched or exceeded GloFAS performance on one-year events.\n"
     "The AI model scored higher across continents and return periods, with three statistically insignificant differences: one-year events in Africa, and five- and ten-year events in Asia. Large regional gaps remained. For five-year events, mean F1 was only 0.21 in South America, compared with 0.46 in the Southwest Pacific."),
    ("Critical assessment",
     "A major strength is testing on unseen places and periods. The comparison also favoured GloFAS, which was partly evaluated where it had been calibrated. However, GloFAS could only be benchmarked at zero lead time, so the two systems were not compared at equal future horizons. Better relative performance does not mean forecasts are always accurate: several F1 scores remain low. Reliability was difficult to explain from catchment characteristics. Most authors were affiliated with Google, which has deployed the model operationally; although the paper declares no competing interests, independent evaluation would be valuable."),
    ("Conclusion",
     "The study shows that machine learning can extend useful flood warning time in data-scarce areas. The system was incorporated into a free public warning service covering more than 80 countries. The authors argue that sharing more streamflow data is essential for further improvement. The key lesson for forecasting is that realistic out-of-sample testing and event-focused measures matter as much as the choice of model."),
]

wc = sum(len(t.split()) for _, t in BODY)
print("Summary body word count (headings, title, citation and notes excluded):", wc)

d = Document()
st = d.styles["Normal"]; st.font.name = "Calibri"; st.font.size = DPt(11)
for s in d.sections:
    s.left_margin = s.right_margin = DInches(1); s.top_margin = s.bottom_margin = DInches(0.8)
d.add_heading(TITLE, 1)
d.add_paragraph("Assignment 2: Research Paper (Group Work)\nName: ______________   Student ID: ______________\nGroup members: ______________")
p = d.add_paragraph(); p.add_run("Paper: ").bold = True; p.add_run(CITATION)
for head, text in BODY:
    d.add_heading(head, 2)
    for para in text.split("\n"):
        d.add_paragraph(para)
d.add_paragraph(f"Word count: {wc} (summary text only; excludes title, headings, names, reference and the note below).").runs[0].italic = True
n = d.add_paragraph("AI-use note: Claude Code (Anthropic) helped select the paper and drafted this summary. [Edit to state truthfully what you did, following your course rules.]"); n.runs[0].italic = True
d.save("handin/Paper_Summary.docx")

# ---------------- slides
NAVY, BLUE, PALE, INK, WHITE, AMBER = "0B2E4F", "1B6CA8", "E8F1F8", "1C2B36", "FFFFFF", "D98E04"
rgb = RGBColor.from_string
prs = Presentation(); prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)


def new(title, dark=False):
    s = prs.slides.add_slide(prs.slide_layouts[5])
    f = s.background.fill; f.solid(); f.fore_color.rgb = rgb(NAVY if dark else WHITE)
    t = s.shapes.title; t.left, t.top, t.width, t.height = Inches(0.7), Inches(0.4), Inches(11.9), Inches(1.1)
    t.text = title; tf = t.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    q = tf.paragraphs[0]; q.alignment = 1; q.font.size = Pt(34); q.font.bold = True; q.font.name = "Cambria"; q.font.color.rgb = rgb(WHITE if dark else NAVY)
    return s


def text(s, x, y, w, h, items, size=18, color=INK, bold=False):
    tf = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h)).text_frame; tf.word_wrap = True
    for i, item in enumerate(items):
        q = tf.paragraphs[0] if i == 0 else tf.add_paragraph(); q.text = item; q.space_after = Pt(12)
        q.font.size = Pt(size); q.font.color.rgb = rgb(color); q.font.bold = bold; q.font.name = "Calibri"


def card(s, x, y, w, h, big, small, bigsize=40):
    c = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    c.adjustments[0] = 0.08; c.fill.solid(); c.fill.fore_color.rgb = rgb(PALE); c.line.fill.background(); c.shadow.inherit = False
    text(s, x + 0.2, y + 0.2, w - 0.4, 1.0, [big], bigsize, BLUE, True)
    text(s, x + 0.2, y + 1.25, w - 0.4, h - 1.35, [small], 16)


def notes(s, t): s.notes_slide.notes_text_frame.text = t


s = new("Global prediction of extreme floods in ungauged watersheds", True)
s.shapes.title.top = Inches(1.7); s.shapes.title.height = Inches(1.9)
text(s, 0.8, 4.1, 11.5, 1.0, ["Nearing et al. (2024), Nature 627: 559-563"], 22, "CFE3F5")
text(s, 0.8, 5.5, 11.5, 1.2, ["Assignment 2: Research Paper (Group Work)", "Presenter: ______________   Student ID: ______________"], 16, "CFE3F5")
notes(s, "Introduce the paper: a 2024 Nature article on forecasting river floods with machine learning, including places with no river gauges.")

s = new("The problem: many rivers have no gauges")
card(s, 0.7, 1.9, 3.8, 2.9, "Ungauged", "Many watersheds have no local streamflow record to calibrate a traditional model")
card(s, 4.75, 1.9, 3.8, 2.9, "~90%", "of the 1.8 billion people vulnerable to flood risks live in low- and middle-income countries (cited by the paper)")
card(s, 8.8, 1.9, 3.8, 2.9, "GloFAS", "The Global Flood Awareness System is the benchmark")
text(s, 0.7, 5.3, 11.9, 1.2, ["Research question: can AI trained on open public data forecast extreme river events reliably worldwide, and how does it compare with GloFAS?"], 22, NAVY, True)
notes(s, "Why it matters: early warnings save lives, but the places most at risk often lack the data traditional models need.")

s = new("The forecasting model")
steps = [("Past 365 days", "weather inputs, read by the first LSTM (encoder)"), ("Next 7 days", "weather forecasts, read by a second LSTM (decoder)"), ("Daily river flow", "a probability distribution for each day and lead time")]
for i, (a, b) in enumerate(steps):
    card(s, 0.7 + i * 4.2, 1.9, 3.5, 2.7, a, b, 28)
    if i < 2:
        arr = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(4.35 + i * 4.2), Inches(3.0), Inches(0.4), Inches(0.4)); arr.fill.solid(); arr.fill.fore_color.rgb = rgb(AMBER); arr.line.fill.background()
text(s, 0.7, 5.0, 11.9, 1.9, ["Basin characteristics are also inputs. Past streamflow is not.", "Results use the average of the median forecasts from three separately trained models."])
notes(s, "LSTM is a neural network designed for sequences, so it suits time series. Not using past streamflow lets it work where no gauge exists.")

s = new("A demanding test: unseen places and periods")
card(s, 0.7, 1.9, 3.8, 2.9, "5,680", "river gauges used in cross-validation")
card(s, 4.75, 1.9, 3.8, 2.9, "1984-2021", "evaluation period, predicted out of sample in time and place")
card(s, 8.8, 1.9, 3.8, 2.9, "F1", "combines precision (were warnings right?) and recall (were events caught?)")
text(s, 0.7, 5.2, 11.9, 1.7, ["Extreme events are defined by return periods (for example, a 5-year flood level).", "A hit means predicted and observed flow cross their thresholds within two days. Differences are tested with paired Wilcoxon tests."])
notes(s, "This design imitates forecasting in an ungauged basin and avoids data leakage.")

s = new("Results: earlier and generally more reliable")
card(s, 0.7, 1.9, 3.8, 2.9, "70%", "of gauges: AI nowcast better than GloFAS for 2-year events (60% for 5-year events)")
card(s, 4.75, 1.9, 3.8, 2.9, "5 days", "ahead, AI was better than or not statistically different from GloFAS same-day estimates (1-, 2- and 5-year events)")
card(s, 8.8, 1.9, 3.8, 2.9, "5 vs 1", "AI on 5-year events matched or beat GloFAS on 1-year events")
text(s, 0.7, 5.3, 11.9, 1.5, ["Average precision and recall were higher for the AI model at all tested return periods."], 20)
notes(s, "A nowcast is an estimate for the current day. The five-day result compares AI forecasts with GloFAS nowcasts, not GloFAS five-day forecasts.")

s = new("Large regional gaps remain")
card(s, 0.7, 1.9, 5.8, 2.8, "0.21", "AI mean F1 for 5-year events in South America, its lowest continent (GloFAS: 0.15)")
card(s, 6.8, 1.9, 5.8, 2.8, "0.46", "AI mean F1 in the Southwest Pacific, its highest continent")
text(s, 0.7, 5.1, 11.9, 1.9, ["AI scored higher across continents and return periods, except three cases with no significant difference: Africa (1-year) and Asia (5- and 10-year).", "Better than the benchmark does not mean always accurate."], 18)
notes(s, "F1 ranges from 0 to 1. These absolute values show there is still much room to improve.")

s = new("Our critical assessment")
card(s, 0.7, 1.8, 5.8, 4.9, "Strengths", "", 28); card(s, 6.8, 1.8, 5.8, 4.9, "Cautions", "", 28)
text(s, 0.95, 2.9, 5.3, 3.6, ["Large-scale testing on unseen places and periods", "The comparison favoured GloFAS, partly tested where it had been calibrated", "Focus on extreme events"])
text(s, 7.05, 2.9, 5.3, 3.6, ["GloFAS compared only at zero lead time", "Several F1 scores remain low", "Reliability is hard to explain from basin features", "Most authors are linked to Google, which deployed the model; no competing interests declared"])
notes(s, "These are our assessment points. The affiliation is not evidence of bias, but independent evaluation would add confidence.")

s = new("Conclusion", True)
text(s, 0.9, 1.9, 11.5, 4.2, ["Machine learning can extend useful flood warning time in data-scarce areas.",
                              "The system joined a free public warning service covering more than 80 countries.",
                              "The authors say wider sharing of streamflow data is key to further progress.",
                              "Lesson for forecasters: realistic out-of-sample testing and event-focused measures are essential."], 22, WHITE)
text(s, 0.9, 6.4, 11, 0.7, ["Thank you. Questions?"], 24, "CFE3F5", True)
notes(s, "Close with the lesson that links to the course: how a forecast is tested matters as much as the model.")

prs.save("handin/Paper_Presentation.pptx")
print("saved handin/Paper_Summary.docx and handin/Paper_Presentation.pptx")
