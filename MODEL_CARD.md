# Model card

SmartLiva 2.0.0. Every model reads one B-mode image and runs on the CPU through ONNX Runtime. All results are retrospective. None is a clinical performance claim.

**Intended use:** research, and drafting a reading for a physician to check. **Not for:** diagnosis, screening without a physician, or ruling disease out.

## Lesions: RF-DETR-S

- **Finds:** focal fatty change (FFC), focal fatty sparing (FFS), HCC, cyst, hemangioma, dysplastic nodule, CCA.
- **Data:** 19,346 images from partner hospitals in Thailand, whose names are withheld at their request: 15,346 for training, 1,500 for tuning, 2,500 for the locked test. Images that look alike (64-pixel correlation 0.85 or higher) were kept in the same part. The test images were never used to choose a model, and were scored once.
- **Cut-off:** set on the tuning images so that 80% of images without a lesion stay clear.

| | Locked test, 2,500 images | Another hospital, 735 images |
|---|---|---|
| AUROC, any lesion or none | 0.92 (95% CI 0.91 to 0.93) | 0.87 (0.84 to 0.90) |
| Images with a lesion that were flagged | 89% (87 to 91) | 86% (83 to 88) |
| Images without a lesion that stayed clear | 77% (75 to 79) | 68% (58 to 77) |
| Lesions located (overlap 0.5 or higher) | 69% (66 to 72) | not measured |
| mAP50 | 0.50 | not measured |

| Lesion in the locked test | Located (95% CI) | Located with the right type |
|---|---|---|
| FFC | 66% (54 to 78) | 61% (49 to 73) |
| FFS | 76% (70 to 82) | 75% (69 to 81) |
| HCC | 65% (55 to 75) | 61% (51 to 70) |
| Cyst | 75% (68 to 81) | 75% (68 to 81) |
| Hemangioma | 67% (61 to 73) | 61% (54 to 67) |
| Dysplastic | 55% (43 to 68) | 54% (41 to 67) |
| CCA | 64% (54 to 77) | 64% (53 to 76) |

- **Goals set before the test:** flag at least 85% of images with a lesion while at least 75% without one stay clear: met. Locate at least 80% of HCC and of CCA: not met.
- **At the other hospital** ([Xu et al.](https://doi.org/10.5281/zenodo.7272660), 100 normal, 200 benign and 435 malignant images), 68% of malignant images were called HCC or CCA, and so were 25% of benign ones. Do not read the type as a diagnosis.
- **Where it fails:** the data has no patient IDs, so the same patient may be in both training and the locked test. False alarms rise at another hospital, and about a third of HCC and CCA are not located. A box outside the liver outline is shown and named as such, because the outline can be wrong.

## Fibrosis: five ResNet-18 folds

- **Answers:** low, medium or high risk of F2 or higher. In cross-validation, F2 or higher was found in 10%, 24% and 51% of the three groups.
- **Data:** 730 exams from 528 patients at the same partner hospitals as the lesion data, labelled by FibroScan stiffness, not biopsy.
- **Result:** AUROC 0.72 for F2 or higher (95% CI 0.69 to 0.79). It beat three negative controls that cannot see liver texture (AUROC 0.59 to 0.64). A simple texture baseline reaches 0.69.
- **Where it fails:** it misses many advanced cases. The API also returns a stage estimate for research records. The screen does not show it, because predicted stiffness is squeezed toward the average.

## Fat: DINOv3-S with a linear head (experimental)

- **Answers:** fat likely or not likely. No S0 to S3 grade.
- **Data:** 550 images from 55 patients in Poland, labelled by biopsy ([Byra et al.](https://doi.org/10.5281/zenodo.1009146), CC BY 4.0).
- **Backbone:** Meta DINOv3 ViT-S/16, under the DINOv3 License.

| Images | AUROC | Sensitivity | Specificity |
|---|---|---|---|
| Poland, 55 patients, cross-validated | 0.85 (95% CI 0.71 to 0.95) | 79% | 76% |
| BEHSOF (Iran), scanner B | 0.89 (0.85 to 0.93) | 80% | 88% |
| BEHSOF (Iran), scanner A | 0.74 (0.67 to 0.82) | 83% | 43% |

- **Where it fails:** results depend on the scanner. The [BEHSOF](https://doi.org/10.6084/m9.figshare.26389069.v4) images helped choose this model, so those rows are likely optimistic. They were labelled by clinical diagnosis and scored per image, not per patient.

## Organ gate and liver outline

- **Organ gate:** ResNet-18 over 10 organs, accuracy 0.989 on images from scanners it was trained on. It answers "uncertain" below 55% confidence.
- **Where the gate fails:** on scanners it has not seen, it called 603 of 617 images "liver" in a check that it stops other organs, with high confidence. A person must confirm that the image shows the liver.
- **Liver outline:** U-Net, Dice 0.933 on data from the training source and 0.891 on 100 images from another hospital. The results in `results/` were measured on images matching [LUS-7Seg](https://doi.org/10.17632/cwc37g672d.1) (Mendeley Data, CC BY 4.0).
- **Data:** both models came from an earlier project package without a list of their training images. Its calibration file names the [Karim abdominal ultrasound dataset](https://doi.org/10.54718/LZXF6315) (CC BY 4.0), which does not prove it was used for training. **The training datasets of these two models, and their licences, are not documented.** Check this before relying on either model beyond research.

## Fluke risk

A point score from history and blood results. It is not trained, and it does not look at the image.

## Conversion

The organ gate, outline and fibrosis models were converted from PyTorch to ONNX with 16-bit weights. On 150 scans the gate gave the same answer every time, the outlines matched (lowest Dice 0.990), and the fibrosis risk group was the same in 146 of 147.

The lesion model uses 8-bit weights, so its scores depend on the ONNX Runtime version and the processor. `requirements.txt` pins version 1.23.2. On eight sample scans, 1.24 and later changed the top score by up to 0.16, and with 1.23.2 an Intel build differed from an Apple one by up to 0.06. A score close to the cut-off (0.153) can therefore fall on either side of it. In the drawn sample with a lesion, the Apple build marks the area (0.17) and the Intel build does not (0.14). The version used for the locked test was not recorded.
