<div align="center">

<img src="assets/logo.png" alt="SmartLiva logo: a liver under an ultrasound beam" height="96">

# SmartLiva

### Liver ultrasound reading from one image to a report the physician confirms

*The system drafts. The physician decides.*

![Research use only](https://img.shields.io/badge/research%20use%20only-not%20a%20diagnostic%20device-0B4FA8)
![React 19](https://img.shields.io/badge/React-19-20232a?logo=react)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![PyTorch](https://img.shields.io/badge/PyTorch-models-EE4C2C?logo=pytorch&logoColor=white)
![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)

KMUTT

<img src="assets/review.png" alt="SmartLiva review screen: the scan with outlines on the left, findings with agree and correct buttons on the right" width="860">

</div>

> [!IMPORTANT]
> **Real:** the workflow from image to confirmed report, the organ check, the liver outline, the readers and the physician's corrections.
>
> **Demo:** the scans on this page are drawn by computer. They are not patient images, so the findings on them mean nothing clinically. SmartLiva is not a diagnostic device and has not been through a clinical study.

## Contents

[Why it matters](#why-it-matters) · [Workflow](#workflow) · [Screens](#screens) · [Architecture](#architecture) · [Real vs demo](#real-vs-demo) · [Results](#results) · [Limits](#limits) · [Team](#team) · [Image credits](#image-credits) · [License](#license)

## Why it matters

Liver stiffness is usually measured with a dedicated device such as FibroScan. An ordinary B-mode ultrasound image needs no extra equipment. SmartLiva studies how much can be read from that one image, and puts every reading in front of a physician before it becomes a result.

## Workflow

| Step | What happens | Status |
|---|---|---|
| Image | One B-mode image is added as JPG, PNG or DICOM | Working for JPG and PNG. DICOM not tested yet |
| Organ check | An image that is not a liver scan is stopped | Working |
| Liver outline | The liver is outlined on the image | Working |
| Fibrosis | A low, medium or high risk group is given | Working. Not a fibrosis stage |
| Liver fat | A grade from S0 to S3 is suggested | Experimental. Accuracy not measured |
| Focal lesions | Suspected lesions are marked | Working |
| Fluke and bile duct cancer risk | A score is computed from history and blood results | Rule-based, not read from the image |
| Review | The physician agrees with or corrects each finding | Working. Required before saving |
| Report | A draft is written for the physician to edit | Working, from a template |

## Screens

The interface is in Thai. All scans are computer-drawn.

| Web | |
|---|---|
| ![Upload](assets/upload.png)<br>Add an image | ![Reading](assets/reading.png)<br>The image is checked and read step by step |

## Architecture

```mermaid
flowchart LR
  IMG["Ultrasound image"] --> WEB["Web app"]
  WEB --> API["FastAPI"]
  API --> GATE{"Quality and<br/>organ check"}
  GATE -- not a liver scan --> STOP["Stop"]
  GATE -- liver --> OUT["Liver outline"]
  OUT --> FIB["Fibrosis risk"]
  OUT --> FAT["Liver fat"]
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
| Report draft | Written from a template | A local MedGemma 2 writer is supported, but not tested with the real model |

## Results

Internal results on retrospective data. None of them is a clinical performance claim.

| Result | Number | Read it with |
|---|---|---|
| Organ check, 10 classes | accuracy 0.989 | Internal test images |
| Liver outline | Dice 0.93 | Same source as the training data, so expect less on other machines |
| Fibrosis F2 or higher, against FibroScan | AUROC 0.72 (95% CI 0.69 to 0.79) | Cross-validated, 730 exams from 528 patients. A simple texture baseline reaches 0.69 |
| Focal lesion detection | recall 0.61, mAP50 0.68 | Validation set used to pick the model, so likely optimistic |
| Liver fat | not measured | The grade on screen is experimental |

## Limits

- It has not been compared with physicians in a clinical study.
- It has not been tested prospectively on other hospitals and scanners.
- The fibrosis reader gives a risk group and misses many advanced cases.
- It reads one image at a time, while a real exam uses many views.

## Team

A team project at King Mongkut's University of Technology Thonburi (KMUTT).

## Image credits

All scans on this page were drawn by computer for this demo.

## License

All rights reserved. This page is a showcase: the source code, model weights and patient data are not public.
