# STA3050X: CAT 2 and Assignment 3

Two separate pieces of work, each out of 20 marks.

| Folder | Questions | Report |
|---|---|---|
| `CAT2/` | Q1 (Nairobi weather), Q2 (Delhi climate) | `CAT2_Report.docx` |
| `Assignment3/` | Q3 (Kenya food prices), Q4 (Monash ARIMA) | `Assignment3_Report.docx` |

## Run

Install: `pip install -r requirements.txt`

Run each script from inside its own folder:

    cd CAT2
    python q1_nairobi.py
    python q2_delhi.py
    python build_report.py

    cd ../Assignment3
    python q3_foodprices.py
    python q4_arima.py
    python build_report.py

The scripts print their results to the console. The saved copies are `q*_output.txt`.
The report text is written in `build_report.py`, so numbers quoted in sentences do not update by themselves if the data changes.

## Data (in `data/`)

| Folder | Source |
|---|---|
| `nairobi/` | https://www.kaggle.com/datasets/johnkiriba/nairobi-weather-data |
| `delhi/` | https://www.kaggle.com/datasets/sumanthvrao/daily-climate-time-series-data |
| `jfsm/` | https://microdata.worldbank.org/catalog/8115 (KEN_JMR_data.zip) |
| `monash/` | https://zenodo.org/records/4654833 (FRED-MD) |

These datasets are updated by their owners, so a new download may differ from the copy used here.
