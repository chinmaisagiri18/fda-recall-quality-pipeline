# Findings (generated 2026-12-06, keyword baseline)

Data: 18,201 FDA drug recalls reported 2012-06-20 to 2026-11-25. Root-cause method: keyword 18,201. One raw record (no recall_number) was quarantined.

"Last 5 full years" = 2021 to 2025. Trend windows: 2023 to 2025 vs 2020 to 2022.

## Which root causes drive Class I injectable recalls?

| root_cause_name | class1_injectable_recalls | pct_of_class1_injectable | all_recalls_last_5y | pct_of_all_last_5y |
| --- | --- | --- | --- | --- |
| Particulate or foreign matter | 37 | 37.8 | 160 | 3.2 |
| Labeling or mislabeling | 21 | 21.4 | 207 | 4.1 |
| Lack of sterility assurance | 20 | 20.4 | 1516 | 30.1 |
| Temperature or storage excursion | 12 | 12.2 | 35 | 0.7 |
| Other or unclear | 4 | 4.1 | 244 | 4.8 |
| Subpotent or superpotent | 3 | 3.1 | 238 | 4.7 |
| Microbial contamination | 1 | 1.0 | 66 | 1.3 |
| Container or closure defect | 0 | 0.0 | 98 | 1.9 |
| Undeclared active ingredient | 0 | 0.0 | 8 | 0.2 |
| CGMP deviation | 0 | 0.0 | 1781 | 35.3 |
| Failed dissolution or content uniformity | 0 | 0.0 | 152 | 3.0 |
| Unapproved or marketed without approval | 0 | 0.0 | 124 | 2.5 |

## Which injectable root causes are rising (last 3 full years vs the 3 before)?

| root_cause_code | root_cause_name | recent_3y | prior_3y | change | pct_change |
| --- | --- | --- | --- | --- | --- |
| PARTICULATE | Particulate or foreign matter | 64 | 33 | 31 | 94.0 |
| POTENCY | Subpotent or superpotent | 43 | 22 | 21 | 95.0 |
| MICROBIAL | Microbial contamination | 8 | 1 | 7 | 700.0 |
| LABELING | Labeling or mislabeling | 37 | 31 | 6 | 19.0 |
| DISSOLUTION | Failed dissolution or content uniformity | 3 | 0 | 3 | n/a |
| CROSS_CONTAMINATION | Cross-contamination | 4 | 3 | 1 | 33.0 |
| STABILITY | Stability failure | 11 | 11 | 0 | 0.0 |
| CONTAINER | Container or closure defect | 16 | 18 | -2 | -11.0 |
| IMPURITY | Impurity or degradant out of specification | 15 | 19 | -4 | -21.0 |
| UNAPPROVED | Unapproved or marketed without approval | 1 | 5 | -4 | -80.0 |
| OTHER | Other or unclear | 24 | 30 | -6 | -20.0 |
| TEMPERATURE | Temperature or storage excursion | 3 | 21 | -18 | -86.0 |

## How long do recalls stay open, by root cause?

| root_cause_name | terminated_recalls | median_days_to_termination |
| --- | --- | --- |
| Microbial contamination | 623 | 1279.0 |
| Unapproved or marketed without approval | 487 | 785.0 |
| Subpotent or superpotent | 755 | 666.0 |
| CGMP deviation | 2341 | 661.0 |
| Lack of sterility assurance | 5501 | 613.0 |
| Particulate or foreign matter | 572 | 593.5 |
| Failed dissolution or content uniformity | 367 | 525.0 |
| Container or closure defect | 183 | 516.0 |
| Undeclared active ingredient | 30 | 512.0 |
| Impurity or degradant out of specification | 681 | 511.0 |
| Stability failure | 155 | 473.0 |
| Other or unclear | 1080 | 381.0 |

## How concentrated are recalls among repeat firms?

| is_repeat_recaller | firms | recalls | pct_of_recalls |
| --- | --- | --- | --- |
| True | 514 | 16506 | 90.7 |
| False | 981 | 1695 | 9.3 |
