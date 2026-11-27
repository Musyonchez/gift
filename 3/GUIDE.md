# Folder 3: a newcomer's guide

This guide explains what is in this folder, how to work through it, and how to package and submit it.

**Just submitting?** The files are ready in `handin/`. Go to section 6.

**Folder 3 holds two independent pieces of work.** Package and submit them separately.

| | CAT 2 | Assignment 3 |
|---|---|---|
| Brief | `STA3050X_CAT2.pdf.pdf` | `STA3050X_Assignment3.pdf.pdf` |
| Work folder | `CAT2/` | `Assignment3/` |
| Questions | 1 and 2 | 3 and 4 |
| Marks | 20 | 20 |
| Report | `CAT2_Report.docx` | `Assignment3_Report.docx` |
| Data used | `data/nairobi`, `data/delhi` | `data/jfsm`, `data/monash` |

Both briefs ask for two things: **code** and **written documentation**.

## 1. What the files are

| File or folder | What it is | Should you read it? |
|---|---|---|
| `*.pdf.pdf` | The lecturer's questions | Yes, first |
| `*_Report.docx` | Your written answers | Yes, carefully |
| `q1_...py` to `q4_...py` | The analysis code, one file per question | Yes |
| `q*_output.txt` | What each script printed | Use it to check numbers in the report |
| `q*.csv` | Result tables the reports are built from | Only to check a table |
| `figs/` | The charts | Look at them alongside the report |
| `build_report.py` | Creates the Word report | Only if you need to rebuild it |
| `report_helpers.py` | Shared code for both report builders | No, but both need it |
| `data/` | The downloaded datasets | Glance at them |
| `handin/` | The files to submit, one subfolder per paper (section 7) | Yes, before submitting |
| `requirements.txt` | Python packages needed | Used once, when installing |
| `README.md` | Short run instructions and data links | Quick reference |

You can ignore any `__pycache__` folder. Python creates it automatically.

## 2. How to work through it

Do one paper at a time. For each question:

1. Read the question in the PDF brief.
2. Read the matching section of the report.
3. Look at each figure and say in your own words what it shows.
4. Open the script. The comment headings follow the parts of the question.
5. Pick three numbers from the report and find them in the output file or a CSV.
6. Close everything and explain the answer aloud. Reread whatever you cannot explain.

A suggested order is Q2, Q1, Q3, then Q4. Q2 introduces ideas the others use.

## 3. Key ideas in plain words

| Term | Meaning |
|---|---|
| Time series | Values recorded in time order |
| Trend / season / remainder | Long-term movement / repeating pattern / what is left over |
| STL, MSTL | Methods that split a series into those parts, for one season or several |
| Stationary | The series behaves in a stable way over time: its average and spread do not drift |
| Differencing | Replacing each value with its change from an earlier value |
| ADF test | Starts by assuming the series is **not** stationary (has a unit root) |
| KPSS test | Starts by assuming the series **is** stationary |
| p-value | A small value (usually below 0.05) is evidence against a test's starting assumption. A large one does not prove it true |
| ACF / PACF | How a series relates to its own past: overall / after removing the in-between steps |
| AR, MA, ARMA | Models using past values, past surprises, or both |
| ARIMA(p,d,q) | An ARMA model applied after differencing `d` times |
| Exponential smoothing (ETS) | Forecasting that gives recent values more weight |
| Naive forecast | "The next value equals the latest one." A model should beat this |
| AIC, AICc, BIC | Scores balancing fit against complexity. Lower is better |
| RMSE, MASE, RMSSE | Forecast error measures. Lower is better |
| Diebold-Mariano test | Checks whether two models' forecast errors really differ |
| 95% prediction interval | A range meant to contain the future value about 95% of the time |

## 4. What to understand in each question

### CAT 2

**Question 1: Nairobi weather**
- The data covers only one year. Why can a yearly season not be estimated from it?
- Why does the lag-365 plot have only one point?
- Why did the 7-day plus 183-day decomposition (MSTL) fail?
- Why is a log transform not justified here?
- What do the robustness weights do when there is a temperature spike?

**Question 2: Delhi climate**
- Why did the impossible pressure values need cleaning first?
- Why do the ADF and KPSS decisions change with their lag settings?
- Why is the minimum differencing order technically zero under the default KPSS setting?
- What is gained and lost with fractional differencing compared with first differencing?
- How do AR, MA and ARMA patterns differ on ACF and PACF plots?

### Assignment 3

**Question 3: Kitui Central food prices**
- Why was data from 2023 onwards left out? This is a **judgement call that the data producer has not confirmed**.
- The series is a food price measure, not the price of one named food.
- Why is ARMA(1,1) not preferred even though it has the lowest AICc and BIC?
- Why can we not claim that any model securely beats the naive forecast?

**Question 4: Monash series T19**
- Why was the data differenced twice, and what warning sign suggested that might be too much?
- Why was the model with the lowest AICc rejected?
- What does ARIMA(5,2,1) still fail to explain?
- Why do the prediction intervals work in some periods and fail around 2008 to 2010?

## 5. Running the code (test before you submit)

You need Python. Open a terminal **in folder 3** and install the packages:

```
pip install -r requirements.txt
```

Run the scripts **from inside their own folders**, because they use relative file paths.

For CAT 2, starting in folder 3:

```
cd CAT2
python q1_nairobi.py
python q2_delhi.py
```

For Assignment 3, starting in folder 3 again:

```
cd Assignment3
python q3_foodprices.py
python q4_arima.py
```

Some scripts take a while because they fit many models. Each prints its results and rewrites its figures and tables. The saved `q*_output.txt` files are not updated unless you redirect the output, for example `python q1_nairobi.py > q1_output.txt`.

> **Warning:** `python build_report.py` **overwrites the Word report**. Any edits you made in Word are lost. If you only need to edit wording, your name or the AI-use note, edit in Word and do not run it. To test it, use a copy of the whole folder.
>
> The sentences in the reports are typed into `build_report.py`. If results change, the numbers in those sentences do not update by themselves.

## 6. Finishing each report

Everything to be submitted is in `handin/`. **Edit the reports in `handin/`**, because those are the copies you upload:

- `handin/CAT2/CAT2_Report.docx`
- `handin/Assignment3/Assignment3_Report.docx`

Do this for **both** reports:

1. Add your name and student ID on the first page.
2. Rewrite the **AI-use note** at the end so it states truthfully what you did and what AI did. The draft was produced with AI help. **Check what your lecturer allows before submitting**, especially for the CAT.
3. Read the whole report in Word. Check that tables and figures fit the pages. The layout has not been checked.
4. Make sure you can explain every method and result.
5. Save and close Word. A file starting with `~$` is a temporary Word file that normally means the document is still open; do not upload it.

The reports in `CAT2/` and `Assignment3/` are the working originals. Edits made in `handin/` do not change them.

## 7. What to submit (already packaged)

```
handin/
├── CAT2/
│   ├── CAT2_Report.docx
│   └── CAT2_Code_Package.zip
└── Assignment3/
    ├── Assignment3_Report.docx
    └── Assignment3_Code_Package.zip
```

Each paper has two files: the written report and a ZIP with the code and data. You only need the one subfolder for the paper you are submitting.

**What is in each ZIP:** the paper's scripts, saved output, result tables and figures, `requirements.txt`, `report_helpers.py`, and the data files the code reads. The report is not inside the ZIP, so editing it does not require a new ZIP.

**Tested:** both ZIPs were unzipped into empty folders and all their scripts, including `build_report.py`, ran without errors on the computer where they were made. This does not guarantee they will run with different Python or package versions.

**If you change any code or data,** the ZIP does not update by itself. Rebuild it from the changed files, keeping the same folder layout, then test it again.

**File names:** check your course page for the required names, file types and upload method. They are not given in this folder. If there is no rule, a clear choice is to put `Surname_StudentID_` in front of each file name.

**Size limit:** if a ZIP is too big for the upload page, ask the lecturer whether you may leave out the data and give the download links in `README.md`.

## 8. Submitting

For each paper:

- [ ] Correct assignment page on the course site
- [ ] Deadline checked
- [ ] Opened the matching `handin/` subfolder
- [ ] Name and student ID added
- [ ] AI-use note is truthful
- [ ] Report saved and Word closed
- [ ] ZIP opened once to confirm its contents (do not edit inside it)
- [ ] CAT 2 files go to CAT 2, Assignment 3 files go to Assignment 3
- [ ] Both files uploaded and the final submit button pressed
- [ ] Confirmation saved (receipt, email or screenshot)
- [ ] Backup of exactly what you uploaded kept

These are two submissions, so go through the checklist twice.
