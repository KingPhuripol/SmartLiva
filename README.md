<div align="center">

<img src="frontend/public/smartliva-logo.png" alt="SmartLiva logo: a liver under an ultrasound beam" height="96">

# SmartLiva

### Liver ultrasound reading from one image to a report the physician confirms

*The system drafts. The physician decides.*

![Research use only](https://img.shields.io/badge/research%20use%20only-not%20a%20diagnostic%20device-0B4FA8)
![React 19](https://img.shields.io/badge/React-19-20232a?logo=react)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![ONNX Runtime](https://img.shields.io/badge/ONNX%20Runtime-on%20the%20CPU-005CED?logo=onnx&logoColor=white)
![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)

KMUTT

<img src="docs/review.png" alt="SmartLiva review screen: the scan with outlines on the left, findings with agree and correct buttons on the right" width="860">

</div>

> [!IMPORTANT]
> **Real:** the workflow from image to confirmed report, the organ check, the liver outline, the readers and the physician's corrections.
>
> **Demo:** every scan in this repository is drawn by computer. None is a patient image, so the findings on them mean nothing clinically. SmartLiva is not a diagnostic device and has not been through a clinical study.

## Contents

[Why it matters](#why-it-matters) · [Run it](#run-it) · [Workflow](#workflow) · [Screens](#screens) · [Architecture](#architecture) · [Real vs demo](#real-vs-demo) · [Results](#results) · [Limits](#limits) · [Data](#data) · [Develop](#develop) · [Team](#team) · [Image credits](#image-credits) · [License](#license)

## Why it matters

Liver stiffness is usually measured with a dedicated device such as FibroScan. An ordinary B-mode ultrasound image needs no extra equipment. SmartLiva studies how much can be read from that one image, and puts every reading in front of a physician before it becomes a result.

## Run it

Needs Python 3.10 or later and Node 22 or later. No graphics card is needed.

The models (about 270 MB) are on Hugging Face at [Nano2527/SmartLiva](https://huggingface.co/Nano2527/SmartLiva). Request access on that page and wait for approval. Then get the code, sign in once and start the app:

```bash
git clone https://github.com/KingPhuripol/SmartLiva.git && cd SmartLiva
```

```bash
pip install -U huggingface_hub && hf auth login
```

```bash
scripts/run.sh
```

Open http://localhost:8000 and try a drawn scan, or add your own. If port 8000 is in use, run `scripts/run.sh --port 8010`. After the first run it works without internet, and images do not leave the machine.

With Docker, download the models first: `scripts/get_models.sh && docker compose up --build`.

## Workflow

| Step | What happens | Status |
|---|---|---|
| Image | One B-mode image is added as JPG, PNG or DICOM | Working. DICOM tested with a generated file, not with files from a scanner |
| Organ check | An image that is not a liver scan is stopped | Reliable only on scanners it was trained on. The physician must confirm the organ |
| Liver outline | The liver is outlined on the image | Working |
| Fibrosis | A low, medium or high risk group is given | Working. Not a fibrosis stage |
| Liver fat | Fat likely, or not likely | Experimental. No S0 to S3 grade |
| Focal lesions | Suspected lesions are marked | Working |
| Fluke and bile duct cancer risk | A score is computed from history and blood results | Rule-based, not read from the image |
| Review | The physician agrees with or corrects each finding | Working. Required before saving |
| Report | A draft is written for the physician to edit | Working, from a fixed template. No language model |

## Screens

The interface is in Thai. All scans are computer-drawn.

| Web | |
|---|---|
| ![Upload](docs/upload.png)<br>Add an image | ![Reading](docs/reading.png)<br>The image is checked and read step by step |

## Architecture

```mermaid
flowchart LR
  IMG["Ultrasound image"] --> WEB["Web app"]
  WEB --> API["FastAPI"]
  API --> GATE{"Quality and<br/>organ check"}
  GATE -- not a liver scan --> STOP["Stop"]
  GATE -- liver --> OUT["Liver outline"]
  OUT --> FIB["Fibrosis risk"]
  GATE -- liver --> FAT["Liver fat"]
  OUT --> LES["Focal lesions"]
  HX["History and<br/>blood results"] --> FLUKE["Fluke risk score"]
  FIB & FAT & LES & FLUKE --> REV["Physician review"]
  REV --> REP["Report"]
```

## Real vs demo

| Item | Real | Demo or simulated |
|---|---|---|
| Upload, reading, review, report | Working software | |
| Findings on screen | Output of the real models | Run on a drawn scan on this page |
| A reader that cannot answer | The screen says "not assessed" and never fills in a normal result | |
| Where it runs | On one computer, on the CPU, without internet | |

## Results

Internal results on retrospective data. None of them is a clinical performance claim. [MODEL_CARD.md](MODEL_CARD.md) describes each model and where it fails, and [`results/`](results) has the full numbers.

| Result | Number | Read it with |
|---|---|---|
| Organ check, 10 classes | accuracy 0.989 | Scanners it was trained on. On new scanners it called 603 of 617 images liver in a check that it stops other organs |
| Liver outline | Dice 0.93, and 0.89 on 100 images from another hospital | Expect less on other machines |
| Fibrosis F2 or higher, against FibroScan | AUROC 0.72 (95% CI 0.69 to 0.79) | Cross-validated, 730 exams from 528 patients. A simple texture baseline reaches 0.69 |
| Focal lesions, any or none | flags 89% of images with a lesion and leaves 77% of the others clear, AUROC 0.92 | 2,500 test images scored once. No patient IDs, so a patient may also be in the training data |
| Focal lesions at another hospital | 86% and 68%, AUROC 0.87 | 735 public images. A quarter of benign lesions were called HCC or CCA |
| Locating HCC and CCA | 65% and 64% | Below the goal of 80% |
| Liver fat, yes or no | AUROC 0.85 (95% CI 0.71 to 0.95) | Experimental. Cross-validated on 55 biopsied patients in Poland. On one other scanner it reached 0.74 and called more than half of the livers without fat fatty |

## Limits

- On a new scanner the organ check lets almost every image through, so a person must confirm that the image shows the liver.
- It has not been compared with physicians in a clinical study.
- It has not been tested prospectively on other hospitals and scanners.
- The fibrosis reader gives a risk group and misses many advanced cases.
- It reads one image at a time, while a real exam uses many views.

## Data

This repository holds no patient data: no scans, image lists or per-patient results. The lesion and fibrosis models were trained on images from partner hospitals in Thailand, whose names are withheld at their request. The known public datasets are credited in [MODEL_CARD.md](MODEL_CARD.md). The training data of the organ check and the liver outline is not documented.

Reviews saved in the app, including the image, stay in `data/` on the machine running it.

## Develop

```bash
python3 -m pytest
cd frontend && npm run lint && npm run build
```

```text
app.py                 starts the API and serves the web app
backend/src/api        endpoints and the report template
backend/src/workflow   organ gate and the four readers
backend/src/models     image quality, liver outline, preprocessing
frontend/src           screens (React)
results/               measured numbers behind the tables above
```

## Team

A team project at King Mongkut's University of Technology Thonburi (KMUTT).

## Image credits

All scans in this repository were drawn by computer for this demo.

## License

All rights reserved for the code and the trained weights. RF-DETR is Apache-2.0. The fat model contains Meta's DINOv3 backbone, under the [DINOv3 License](licenses/DINOv3-LICENSE.md).
