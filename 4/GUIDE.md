# Folder 4: a newcomer's guide

## 1. The task

**Assignment 2: Research Paper (group work), 20 marks, 2 weeks.** The brief is `Group Work_Assignment 2.pdf`.

| The brief asks for | What is here |
|---|---|
| A published paper, not older than 10 years, on applied time series or forecasting | Published in 2024, on forecasting daily river flow |
| From a highly rated publisher | *Nature* (Springer Nature) |
| A brief summary of 500 words | `handin/Paper_Summary.docx` |
| Each member participates and presents | `handin/Paper_Presentation.pptx` |
| Each member uploads individually to Blackboard (link under Week 11) | See section 6 |

**Agree on the paper with your group first.** It was suggested with AI help, and your group has not necessarily approved it. If the lecturer expects each group to use a different paper, check that this one is acceptable.

## 2. What is in this folder

| File | What it is |
|---|---|
| `Group Work_Assignment 2.pdf` | The brief. Read it first |
| `paper/Nearing_et_al_2024_Nature.pdf` | The original paper, open access under a CC BY 4.0 licence |
| `handin/Paper_Summary.docx` | The summary to upload |
| `handin/Paper_Presentation.pptx` | 8 slides with speaker notes |
| `build_handin.py` | Creates both files in `handin/`. You normally do not need it |

> **Warning:** running `python build_handin.py` **overwrites both files in `handin/`**, including your name and any edits. Edit in Word and PowerPoint instead.

## 3. How to work through it

1. Read the brief.
2. Read the paper's opening paragraph (the abstract), then **Conclusion and discussion**.
3. Read the rest of the main article, studying Figures 1 to 4.
4. Read these parts of **Methods**: AI model, Experiments, GloFAS and Metrics.
5. Read the summary and check its claims against the paper.
6. Go through the slides and speaker notes.
7. Explain the paper aloud without looking.

## 4. The key ideas in plain words

| Term | Meaning |
|---|---|
| Streamflow | How much water is flowing in a river |
| Gauge | A station that measures it |
| Ungauged watershed | A river area with no such station |
| LSTM | A type of neural network designed for data in sequence, such as daily values |
| Encoder / decoder | Here, one part reads past weather and the other works through the forecast days |
| Lead time | How far ahead the forecast is |
| Nowcast | An estimate for the current day (zero lead time) |
| GloFAS | The established global flood system used for comparison |
| Return period | A "5-year flood" is a level expected on average once in five years. It can happen two years in a row |
| Precision | Of the floods predicted, how many happened |
| Recall | Of the floods that happened, how many were predicted |
| F1 | One score combining precision and recall, from 0 to 1. Higher is better |
| Cross-validation | Repeatedly testing a model on data held back from its training |
| Data leakage | Test information accidentally reaching the model during training |

## 5. Presenting

The brief does not give a time limit, so ask your lecturer or group. Divide the 8 slides so every member speaks. One possible split for four people:

| Member | Slides | Topic |
|---|---|---|
| 1 | 1-2 | Introduction and problem |
| 2 | 3-4 | Model and testing |
| 3 | 5-6 | Results and regional gaps |
| 4 | 7-8 | Critical assessment and conclusion |

Be ready for these questions. Check your answers against the paper.

- **Why is this a time series study?** It predicts daily river flow ahead using sequences of past weather and weather forecasts.
- **Does the model use past river flow?** No. This is why it can be applied where there is no gauge.
- **Does "5 days" compare two 5-day forecasts?** No. It compares AI forecasts up to 5 days ahead with GloFAS **same-day** estimates, and the result applies to 1-, 2- and 5-year events.
- **Was AI better everywhere?** No. It was better at many gauges but not all, some differences were not statistically significant, and several scores are low.
- **Is "not statistically different" the same as "equal"?** No. It means the test did not find clear evidence of a difference.
- **Why mention Google?** Most authors were affiliated with it and it deployed the model. The paper declares no competing interests. The affiliation does not show bias; independent checking would simply add confidence.

The "critical assessment" part is a suggested view. Make sure your group agrees with it and can defend it.

## 6. Submitting

Each member does this **individually**.

1. Open the two files in `handin/`.
2. In the summary, add your name, student ID and the group members. On slide 1, add the presenter details.
3. **Rewrite the summary in your own words where your course requires it.** If members upload identical files, ask the lecturer whether that is allowed, as originality software may flag it.
4. Keep the summary at about 500 words. The current summary text is exactly 500 words, not counting the title, headings, names, reference and notes. Ask if your lecturer counts these differently.
5. Edit the **AI-use note** so it is truthful. The paper selection, summary and slides were produced with AI help. Check what your course allows.
6. Open both files and check the layout. Word and PowerPoint could not open them for a visual check when they were made. Slide text fit was only estimated.
7. Save and close. Do not upload temporary files that start with `~$`.
8. Check the course page for required file names and types. A clear option is `Surname_StudentID_Assignment2_Summary.docx`.
9. Upload to Blackboard using the **Week 11** link. The brief does not say whether to upload the slides too; confirm this. The summary is the written work it clearly requires.

### Checklist

- [ ] Group agrees on the paper
- [ ] I read the paper myself
- [ ] Name, student ID and group members added
- [ ] AI-use note is truthful
- [ ] Word count checked after my edits
- [ ] Layout of both files checked
- [ ] I can present my part and answer questions
- [ ] Deadline checked
- [ ] Uploaded through the Week 11 link and final submit pressed
- [ ] Confirmation and a copy of my upload saved

## 7. The reference

Nearing, G. et al. (2024). Global prediction of extreme floods in ungauged watersheds. *Nature*, 627, 559-563. https://doi.org/10.1038/s41586-024-07145-1
