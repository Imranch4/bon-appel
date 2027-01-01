# Bon Appel: sorting French public IT tenders

[![Tests](https://github.com/Imranch4/bon-appel/actions/workflows/tests.yml/badge.svg)](https://github.com/Imranch4/bon-appel/actions/workflows/tests.yml) · [**Open the app**](https://bon-appel.streamlit.app) · [**Video (1 min 22)**](docs/video/bon-appel.mp4), in French · [Version française](README.md)

**Can a small specialised model sort as well as a large AI model, for less money and in less time?**

Every weekday, about 260 public contract notices are published in BOAMP, the official French bulletin of public tenders. Bon Appel reads them and shows a salesperson, every morning, the ones about IT, sorted by category. The project compares four ways of doing this, then puts the best free one online.

[![The page for 17 December 2026](docs/images/page_du_matin.png)](https://bon-appel.streamlit.app)

*The morning of 17 December 2026: 662 notices read, 19 tenders suggested. The app falls asleep after 12 hours without a visit: wake it up and wait a moment.*

## The answer

**No. The large model is clearly better, and the small one does not even beat TF-IDF, a much simpler classic method.** The small model is, however, 9 to 37 times cheaper than the large one, and 2 to 9 times faster, depending on the machine.

| Method | Macro F1 | "Data and AI" found | IT tenders missed out of 195 | Cost of 1,000 notices |
|---|---|---|---|---|
| Keyword rule | 0.67 | 10 of 15 | 32 | under $0.0001 |
| **TF-IDF, used by the app** | 0.71 | 10 of 15 | 6 | under $0.0001 |
| Small specialised model (DistilCamemBERT) | 0.69 | 9 of 15 | 4 | $0.006 |
| **Large model (Mistral Small 3.2)** | **0.81** | **13 of 15** | **0** | $0.238 |

Macro F1 goes from 0 to 1 and gives every category the same weight. Measured on 300 unseen notices, used only once.

- **The large model is the best choice:** for a salesperson, a missed tender costs more than a notice read for nothing. But it needs a paid account.
- **The free app uses TF-IDF:** in this test, it misses 6 tenders, against 23 for the official BOAMP filter. On a real morning, this advantage is not certain yet.
- **The small model was dropped** by a rule written before the test: at equal quality, the simplest method wins.

Ranges, timings and the analysis of 30 errors are in the [final evaluation](docs/09_evaluation.md), in French.

## Goals

They were set before building the models. Results for TF-IDF, the method used by the app:

| Goal | Limit | Result | |
|---|---|---|---|
| Macro F1 over six categories | 0.70 or more | 0.71 | ✅ Met |
| "Data and AI" tenders missed | 20% or less | 33% | ❌ **Missed** |
| Useful share of the suggested list | 80% or more | 88% | ✅ Met |
| Time per notice, without a GPU | 1 second or less | 0.0013 second | ✅ Met |

## How it works

```mermaid
flowchart LR
  A["BOAMP<br/>open API"] --> B["Cleaning<br/>contacts removed"] --> C["Entry filter<br/>official keywords and codes"] --> D["TF-IDF<br/>category and confidence"] --> E["Morning page<br/>Streamlit"]
```

- **When in doubt, a notice is not hidden.** If the model puts it off topic without being sure, it goes to a "to check" section. In the test, 5 of the 6 missed tenders were there.
- **Buyers' names and e-mail addresses** are neither stored nor displayed.
- **Sorting is also available as a service** (FastAPI). One Docker image holds both the page and the service.
- **Azure hosting is described with Terraform** and its cost is estimated, but it was never created. The app runs on Streamlit Community Cloud.

## Why the results can be trusted

- Training uses notices from 2024 and 2025; the test uses notices from July to November 2026.
- A notice and its correction always stay on the same side.
- The decision rules were written before the measurements, and the test was used only once.
- The large model labels the training set, never the test set.
- **On every change,** a check sorts 150 fixed notices and rejects a worse model.
- **Every Monday,** a monitoring job checks that recent notices still look like the reference period.

## Limits

- **Nobody reviewed the expected answers.** They come from a panel of three AI models: the scores measure agreement with that panel.
- **"Data and AI" remains difficult:** it is rare, with 15 notices out of 300, so its score is not precise.
- **A tender without any IT keyword or code does not appear** in the app.
- The official notice always prevails.

## Run it (Windows)

```powershell
py -3.13 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m pytest -q
.venv\Scripts\streamlit run app\page.py --server.address localhost
```

The last command opens the morning page. It needs no account and no key.

The detailed documentation is in French: [final evaluation](docs/09_evaluation.md), [architecture](docs/04_architecture.md), [application](docs/10_application.md), [deployment](docs/11_deploiement.md), [quality over time](docs/12_qualite.md).

## Data and licence

Notices come from the [BOAMP open API](https://www.data.gouv.fr/datasets/api-boamp), published by DILA under the French Open Licence. This repository holds the numbers and categories of [2,500 training notices](docs/resultats/07_etiquettes_entrainement.csv), [150 development notices](config/petit_lot.csv) and the [300 test notices](docs/resultats/09_reponses.csv), not their texts.

Personal project, with no official link to DILA. Code under the [MIT licence](LICENSE).
