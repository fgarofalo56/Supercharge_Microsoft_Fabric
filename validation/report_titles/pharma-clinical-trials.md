# Report titles: Pharma Clinical Trials

Checked on 2026-12-17 against the deployed semantic model (`pharma-clinical-trials_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Phase III enrolls the most subjects across the studies

### Headline measures

```dax
EVALUATE ROW("Total Subjects", [Total Subjects], "Dropout Rate", [Dropout Rate], "Adverse Events", [Adverse Events], "Serious Adverse Events", [Serious Adverse Events])
```

```text
1000 | 0.198 | 2000 | 445
```

### Enrollments per day by month

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_curve'[enroll_month_start], "Enrollments per Day", [Enrollments per Day]) ORDER BY 'gold_pharma_enrollment_curve'[enroll_month_start]
```

```text
2026-05-01T00:00:00 | 4.5
2026-06-01T00:00:00 | 4.433
2026-07-01T00:00:00 | 4.871
2026-08-01T00:00:00 | 4.032
2026-09-01T00:00:00 | 4.4
2026-10-01T00:00:00 | 3.806
2026-11-01T00:00:00 | 3.733
2026-12-01T00:00:00 | 3.706
```

### Most subjects: Phase III

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_study_summary'[phase], "Total Subjects", [Total Subjects], "Withdrawn Subjects", [Withdrawn Subjects]) ORDER BY [Total Subjects] DESC
```

```text
Phase III | 394 | 83
Phase II | 379 | 67
Phase I | 143 | 35
Phase IV | 84 | 13
```

### Subjects by therapeutic area

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_study_summary'[therapeutic_area], "Total Subjects", [Total Subjects]) ORDER BY [Total Subjects] DESC
```

```text
Respiratory | 203
Metabolic | 187
Neuroscience | 185
Cardiovascular | 173
Oncology | 99
Rare Disease | 70
Immunology | 43
Infectious Disease | 40
```

### Top 10 adverse event terms

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_safety_signals'[meddra_pt], "Adverse Events", [Adverse Events]) ORDER BY [Adverse Events] DESC
```

```text
Fatigue | 122
Pruritus | 112
Hypertension | 110
Cough | 109
Headache | 107
Diarrhoea | 106
Anaemia | 106
Arthralgia | 103
Vomiting | 101
Nausea | 99
Dizziness | 99
Rash | 98
Neutropenia | 96
Back pain | 95
... 20 rows, last: Alopecia | 87
```

### Dropout rate by study

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_study_summary'[study_id], "Dropout Rate", [Dropout Rate]) ORDER BY [Dropout Rate] DESC
```

```text
STUDY-0031 | 0.4118
STUDY-0002 | 0.375
STUDY-0025 | 0.3636
STUDY-0035 | 0.3333
STUDY-0040 | 0.3333
STUDY-0029 | 0.2903
STUDY-0022 | 0.2727
STUDY-0020 | 0.2692
STUDY-0026 | 0.2667
STUDY-0033 | 0.2609
STUDY-0044 | 0.2593
STUDY-0023 | 0.25
STUDY-0012 | 0.2353
STUDY-0017 | 0.2222
... 45 rows, last: STUDY-0038 | 0.05556
```

## Page: Adverse event load and dropout by study, area and phase

### Study size vs dropout rate

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_study_summary'[study_id], "x", [Total Subjects], "y", [Dropout Rate]) ORDER BY [y] DESC
```

```text
STUDY-0031 | 17 | 0.4118
STUDY-0002 | 24 | 0.375
STUDY-0025 | 22 | 0.3636
STUDY-0035 | 27 | 0.3333
STUDY-0040 | 24 | 0.3333
STUDY-0029 | 31 | 0.2903
STUDY-0022 | 22 | 0.2727
STUDY-0020 | 26 | 0.2692
STUDY-0026 | 15 | 0.2667
STUDY-0033 | 23 | 0.2609
STUDY-0044 | 27 | 0.2593
STUDY-0023 | 20 | 0.25
STUDY-0012 | 17 | 0.2353
STUDY-0017 | 27 | 0.2222
... 45 rows, last: STUDY-0038 | 18 | 0.05556
```

### Adverse events per subject by area and phase

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_study_summary'[therapeutic_area], 'gold_pharma_enrollment_study_summary'[phase], "AEs per Subject", [AEs per Subject])
```

```text
Metabolic | Phase IV | 2.571
Metabolic | Phase II | 1.379
Metabolic | Phase III | 1.92
Immunology | Phase II | 2.938
Immunology | Phase III | 1.815
Neuroscience | Phase I | 1.979
Neuroscience | Phase IV | 2.294
Neuroscience | Phase II | 1.893
Neuroscience | Phase III | 1.956
Oncology | Phase I | 1.708
Oncology | Phase II | 1.886
Oncology | Phase III | 1.968
Respiratory | Phase I | 2.02
Respiratory | Phase II | 1.563
... 22 rows, last: Infectious Disease | Phase II | 2.882
```

## Page: Gastrointestinal events lead the organ classes

### Gastrointestinal leads event counts

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_safety_signals'[meddra_soc], "Adverse Events", [Adverse Events], "Serious Adverse Events", [Serious Adverse Events]) ORDER BY [Adverse Events] DESC
```

```text
Gastrointestinal disorders | 396 | 79
Nervous system disorders | 299 | 85
Skin and subcutaneous tissue disorders | 297 | 63
General disorders and administration site conditions | 211 | 44
Blood and lymphatic system disorders | 202 | 36
Musculoskeletal and connective tissue disorders | 198 | 50
Respiratory, thoracic and mediastinal disorders | 198 | 48
Vascular disorders | 110 | 24
Psychiatric disorders | 89 | 16
```

### Drug-related events by preferred term

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_safety_signals'[meddra_pt], "Drug-Related AEs", [Drug-Related AEs]) ORDER BY [Drug-Related AEs] DESC
```

```text
Fatigue | 72
Vomiting | 56
Pruritus | 52
Constipation | 51
Headache | 50
Diarrhoea | 50
Cough | 49
Dizziness | 49
Peripheral neuropathy | 47
Anaemia | 47
Hypertension | 46
Rash | 45
Dyspnoea | 45
Back pain | 45
... 20 rows, last: Alopecia | 39
```

### Events by organ class and study

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_safety_signals'[meddra_soc], 'gold_pharma_safety_signals'[study_id], "Adverse Events", [Adverse Events])
```

```text
Vascular disorders | STUDY-0009 | 2
Vascular disorders | STUDY-0008 | 1
Vascular disorders | STUDY-0007 | 2
Vascular disorders | STUDY-0006 | 2
Vascular disorders | STUDY-0005 | 2
Vascular disorders | STUDY-0004 | 2
Vascular disorders | STUDY-0003 | 1
Vascular disorders | STUDY-0002 | 3
Vascular disorders | STUDY-0001 | 4
Vascular disorders | STUDY-0045 | 2
Vascular disorders | STUDY-0044 | 1
Vascular disorders | STUDY-0043 | 2
Vascular disorders | STUDY-0042 | 4
Vascular disorders | STUDY-0041 | 2
... 396 rows, last: General disorders and administration site conditions | STUDY-0010 | 5
```

### Serious and fatal events by study

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_study_summary'[study_id], "Serious Adverse Events", [Serious Adverse Events], "Fatal SAEs", [Fatal SAEs]) ORDER BY [Serious Adverse Events] DESC
```

```text
STUDY-0010 | 17 | 1
STUDY-0004 | 16 | 1
STUDY-0043 | 15 | 0
STUDY-0011 | 14 | 0
STUDY-0028 | 14 | 0
STUDY-0013 | 14 | 1
STUDY-0037 | 14 | 0
STUDY-0019 | 14 | 1
STUDY-0033 | 13 | 0
STUDY-0003 | 12 | 0
STUDY-0025 | 12 | 2
STUDY-0022 | 11 | 0
STUDY-0045 | 11 | 1
STUDY-0012 | 11 | 0
... 45 rows, last: STUDY-0006 | 1 | 0
```

## Page: Study and site worklist
