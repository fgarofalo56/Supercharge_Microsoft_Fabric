# Report titles: Pharma Clinical Trials

Checked on 2026-12-15 against the deployed semantic model (`pharma-clinical-trials_model`, synthetic data). Each query returns what the visual plots; the first rows are shown. Regenerating the data can change these values, so recheck the titles after a full deploy.

## Page: Phase III and Respiratory lead enrollment; fatigue is the top event term

### Headline measures

```dax
EVALUATE ROW("Total Subjects", [Total Subjects], "Dropout Rate", [Dropout Rate], "Adverse Events", [Adverse Events], "Serious Adverse Events", [Serious Adverse Events])
```

```text
1000 | 0.188 | 2000 | 442
```

### Most subjects: Phase III

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_study_summary'[phase], "Total Subjects", [Total Subjects], "Withdrawn Subjects", [Withdrawn Subjects]) ORDER BY [Total Subjects] DESC
```

```text
Phase III | 420 | 84
Phase II | 359 | 60
Phase I | 140 | 33
Phase IV | 81 | 11
```

### Respiratory enrolls most

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_study_summary'[therapeutic_area], "Total Subjects", [Total Subjects]) ORDER BY [Total Subjects] DESC
```

```text
Respiratory | 201
Metabolic | 179
Neuroscience | 178
Cardiovascular | 156
Oncology | 120
Rare Disease | 87
Infectious Disease | 45
Immunology | 34
```

### Fatigue leads the terms

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_safety_signals'[meddra_pt], "Adverse Events", [Adverse Events]) ORDER BY [Adverse Events] DESC
```

```text
Fatigue | 121
Diarrhoea | 106
Back pain | 106
Cough | 106
Pruritus | 106
Pyrexia | 103
Constipation | 102
Anaemia | 102
Peripheral neuropathy | 101
Dizziness | 101
Arthralgia | 100
Headache | 99
Hypertension | 99
Vomiting | 98
... 20 rows, last: Alopecia | 81
```

### STUDY-0002 has the highest dropout

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_study_summary'[study_id], "Dropout Rate", [Dropout Rate]) ORDER BY [Dropout Rate] DESC
```

```text
STUDY-0002 | 0.3704
STUDY-0033 | 0.3462
STUDY-0040 | 0.3448
STUDY-0029 | 0.3333
STUDY-0035 | 0.2963
STUDY-0008 | 0.2778
STUDY-0031 | 0.2727
STUDY-0013 | 0.2609
STUDY-0034 | 0.2593
STUDY-0042 | 0.25
STUDY-0009 | 0.24
STUDY-0025 | 0.2381
STUDY-0036 | 0.2353
STUDY-0045 | 0.2273
... 45 rows, last: STUDY-0027 | 0.03846
```

### Dropout rate by therapeutic area

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_study_summary'[therapeutic_area], "Dropout Rate", [Dropout Rate]) ORDER BY [Dropout Rate] DESC
```

```text
Infectious Disease | 0.2444
Respiratory | 0.2289
Neuroscience | 0.2079
Oncology | 0.1917
Rare Disease | 0.1839
Cardiovascular | 0.1603
Metabolic | 0.1453
Immunology | 0.1176
```

## Page: Adverse event load and dropout by study, area and phase

### Study size vs dropout rate

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_study_summary'[study_id], "x", [Total Subjects], "y", [Dropout Rate]) ORDER BY [y] DESC
```

```text
STUDY-0002 | 27 | 0.3704
STUDY-0033 | 26 | 0.3462
STUDY-0040 | 29 | 0.3448
STUDY-0029 | 21 | 0.3333
STUDY-0035 | 27 | 0.2963
STUDY-0008 | 18 | 0.2778
STUDY-0031 | 22 | 0.2727
STUDY-0013 | 23 | 0.2609
STUDY-0034 | 27 | 0.2593
STUDY-0042 | 16 | 0.25
STUDY-0009 | 25 | 0.24
STUDY-0025 | 21 | 0.2381
STUDY-0036 | 17 | 0.2353
STUDY-0045 | 22 | 0.2273
... 45 rows, last: STUDY-0027 | 26 | 0.03846
```

### Adverse events per subject by area and phase

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_study_summary'[therapeutic_area], 'gold_pharma_enrollment_study_summary'[phase], "AEs per Subject", [AEs per Subject])
```

```text
Metabolic | Phase IV | 2.091
Metabolic | Phase II | 2.875
Metabolic | Phase III | 1.887
Immunology | Phase II | 2.3
Immunology | Phase III | 3.571
Neuroscience | Phase I | 2.044
Neuroscience | Phase IV | 2.875
Neuroscience | Phase II | 1.833
Neuroscience | Phase III | 2.111
Oncology | Phase I | 1.379
Oncology | Phase II | 1.766
Oncology | Phase III | 1.409
Respiratory | Phase I | 2.4
Respiratory | Phase II | 1.639
... 22 rows, last: Infectious Disease | Phase II | 2.591
```

## Page: Gastrointestinal events lead; STUDY-0010 has the most serious events

### Gastrointestinal leads event counts

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_safety_signals'[meddra_soc], "Adverse Events", [Adverse Events], "Serious Adverse Events", [Serious Adverse Events]) ORDER BY [Adverse Events] DESC
```

```text
Gastrointestinal disorders | 402 | 87
Nervous system disorders | 301 | 76
Skin and subcutaneous tissue disorders | 284 | 64
General disorders and administration site conditions | 224 | 51
Musculoskeletal and connective tissue disorders | 206 | 50
Respiratory, thoracic and mediastinal disorders | 198 | 47
Blood and lymphatic system disorders | 195 | 36
Vascular disorders | 99 | 18
Psychiatric disorders | 91 | 13
```

### Drug-related events by preferred term

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_safety_signals'[meddra_pt], "Drug-Related AEs", [Drug-Related AEs]) ORDER BY [Drug-Related AEs] DESC
```

```text
Fatigue | 61
Constipation | 61
Pruritus | 57
Vomiting | 54
Diarrhoea | 52
Dizziness | 52
Headache | 51
Back pain | 49
Dyspnoea | 49
Peripheral neuropathy | 48
Cough | 47
Nausea | 46
Insomnia | 46
Anaemia | 45
... 20 rows, last: Alopecia | 32
```

### Events by organ class and study

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_safety_signals'[meddra_soc], 'gold_pharma_safety_signals'[study_id], "Adverse Events", [Adverse Events])
```

```text
Vascular disorders | STUDY-0009 | 1
Vascular disorders | STUDY-0006 | 3
Vascular disorders | STUDY-0005 | 1
Vascular disorders | STUDY-0004 | 2
Vascular disorders | STUDY-0003 | 1
Vascular disorders | STUDY-0002 | 3
Vascular disorders | STUDY-0001 | 4
Vascular disorders | STUDY-0045 | 1
Vascular disorders | STUDY-0044 | 2
Vascular disorders | STUDY-0043 | 2
Vascular disorders | STUDY-0042 | 4
Vascular disorders | STUDY-0041 | 3
Vascular disorders | STUDY-0040 | 2
Vascular disorders | STUDY-0039 | 2
... 396 rows, last: General disorders and administration site conditions | STUDY-0010 | 5
```

### STUDY-0010 has most SAEs

```dax
EVALUATE SUMMARIZECOLUMNS('gold_pharma_enrollment_study_summary'[study_id], "Serious Adverse Events", [Serious Adverse Events], "Fatal SAEs", [Fatal SAEs]) ORDER BY [Serious Adverse Events] DESC
```

```text
STUDY-0010 | 18 | 2
STUDY-0028 | 15 | 0
STUDY-0031 | 14 | 0
STUDY-0022 | 14 | 0
STUDY-0043 | 14 | 0
STUDY-0023 | 13 | 1
STUDY-0019 | 13 | 1
STUDY-0036 | 13 | 0
STUDY-0021 | 13 | 0
STUDY-0037 | 12 | 0
STUDY-0014 | 12 | 0
STUDY-0033 | 12 | 0
STUDY-0004 | 12 | 1
STUDY-0002 | 12 | 0
... 45 rows, last: STUDY-0009 | 4 | 0
```

## Page: Study and site worklist
