<p align="center">
  <img src="assets/banner.svg" alt="SmartLiva: reading support for liver ultrasound" width="100%">
</p>

<p align="center">
  <img alt="Status: research prototype" src="https://img.shields.io/badge/status-research%20prototype-0B4FA8?style=flat-square">
  <img alt="Not a diagnostic device" src="https://img.shields.io/badge/not%20a-diagnostic%20device-7A1F3D?style=flat-square">
  <img alt="PyTorch" src="https://img.shields.io/badge/PyTorch-EE4C2C?style=flat-square&logo=pytorch&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white">
  <img alt="React 19" src="https://img.shields.io/badge/React%2019-20232A?style=flat-square&logo=react">
  <img alt="Thai interface" src="https://img.shields.io/badge/interface-ไทย-12806A?style=flat-square">
</p>

<p align="center">
  Give it one B-mode image. It outlines the liver, reads fibrosis risk, fat and focal lesions,<br>
  and drafts a report that a physician corrects and confirms.
</p>

<p align="center">
  <sub>ช่วยแพทย์อ่านภาพอัลตราซาวด์ตับ ผลทุกข้อต้องให้แพทย์ตรวจและยืนยัน</sub>
</p>

> [!IMPORTANT]
> SmartLiva is a research prototype for decision support. It does not diagnose, and it has not been through a clinical study.
> The screenshots below use **computer-drawn scans, not patient images**, so the findings in them mean nothing clinically.

## Screens

<img src="assets/upload.png" alt="Upload screen with an ultrasound sector showing a liver outline and a marked region" width="100%">

<br>

<img src="assets/review.png" alt="Review screen: the scan with outlines on the left, each reader's finding with agree and correct buttons on the right" width="100%">

Each finding sits next to what is known about how well that reader performs. Nothing is saved as a result until the physician has agreed with it or corrected it.

## How it works

```mermaid
flowchart LR
  A[Ultrasound image<br>JPG, PNG, DICOM] --> B{Image quality<br>and organ check}
  B -- not a liver scan --> X[Stop]
  B -- liver --> C[Liver outline]
  C --> D[Fibrosis risk]
  C --> E[Liver fat]
  C --> F[Focal lesions]
  H[Patient history<br>and blood results] --> G[Fluke and bile duct<br>cancer risk score]
  D & E & F & G --> R[Draft report]
  R --> P[Physician corrects<br>and confirms]
```

- **The organ check comes first.** An image that is not judged to be liver ultrasound goes no further.
- **No answer is better than a guess.** When a reader cannot run, the screen says so instead of filling in "normal".
- **The draft report is written from a template.** A local MedGemma 2 writer is supported as an option, but has not been tested with the real model.

## What has been measured

Internal results on retrospective data. None of them comes from an external site or a prospective study.

| Part | Result | Read it with |
| :-- | :-- | :-- |
| Organ check, 10 classes | accuracy 0.989 | internal test images |
| Liver outline | Dice 0.93 | on data from the same source as training, so expect less on other machines |
| Fibrosis F2 or higher, against FibroScan | AUROC 0.72 (95% CI 0.69 to 0.79) | cross-validated, 730 exams from 528 patients. A simple texture baseline reaches 0.69 |
| Focal lesion detection | recall 0.61, mAP@50 0.68 | measured on the validation set used to pick the model, which holds images similar to training ones, so this is likely optimistic |
| Liver fat | experimental | the grade shown on screen has not been measured for accuracy |
| Fluke and bile duct cancer risk | rule-based score | from history and blood results, not from the image |

## Not done yet

- A clinical study comparing it with physicians
- Testing on other hospitals and scanners
- Calibration for a specific ultrasound machine
- A liver fat grade whose accuracy has been measured

## About

A team research project at the SmartMed lab, King Mongkut's University of Technology Thonburi (KMUTT). This page is a showcase: source code, model weights and patient data are not public.

All rights reserved.
