# Programming-language results

| Programming language | Repositories | Repository–hash pairs | English % | Unknown % | Mean repository English % | English % (unknowns removed) | Mean repository English % (unknowns removed) | Top non-English language | Top non-English % |
|---|---:|---:|---:|---:|---:|---:|---:|---|---:|
| Python | 3862 | 8910 | 87.83 | 2.64 | 87.21 | 90.21 | 89.10 | zh | 5.24 |
| TypeScript | 2706 | 3548 | 91.60 | 2.11 | 91.18 | 93.58 | 93.13 | zh | 2.76 |
| JavaScript | 1186 | 1660 | 86.08 | 1.99 | 87.04 | 87.83 | 88.41 | zh | 7.41 |
| Shell | 876 | 1004 | 89.04 | 1.69 | 88.95 | 90.58 | 90.38 | zh | 2.29 |
| HTML | 549 | 2534 | 88.75 | 1.34 | 82.84 | 89.96 | 84.68 | zh | 4.38 |
| Rust | 311 | 390 | 93.08 | 2.05 | 93.05 | 95.03 | 95.23 | zh | 3.33 |
| Go | 268 | 306 | 89.22 | 1.63 | 88.43 | 90.70 | 90.11 | zh | 4.25 |
| C# | 207 | 234 | 92.31 | 1.28 | 93.24 | 93.51 | 94.15 | zh | 2.56 |
| Java | 102 | 111 | 80.18 | 0.90 | 81.86 | 80.91 | 82.67 | zh | 6.31 |
| PowerShell | 97 | 119 | 82.35 | 2.52 | 83.51 | 84.48 | 85.26 | zh | 9.24 |
| Other | 949 | 2032 | 89.96 | 1.57 | 88.13 | 91.40 | 90.19 | zh | 3.59 |
| No language | 728 | 2565 | 90.76 | 0.90 | 85.92 | 91.58 | 86.64 | zh | 4.56 |

Original percentages include unknowns in the denominator. The two adjusted columns exclude unknowns. Repository means give each eligible repository equal weight; repositories with no classified skills are excluded only from the adjusted mean.

Primary language is GitHub's stored `language` value. The 10 languages with the most repositories are shown separately; 949 repositories with other languages form Other. 728 repositories with no detected primary language (often documentation-only) form 'No language' and are reported rather than excluded. See programming_language_groups.csv for the full mapping.

Natural-language labels are the per-hash classifications from the popularity experiment, verified against the same database fingerprint, so its thresholds and manual validation apply here unchanged.

These descriptive associations concern this sample and the stored primary-language metadata. They do not establish causation or represent all GitHub skills. A repository's primary language reflects its code by bytes, not necessarily its skills. Reused hashes connect repositories, so observations are not independent and no hypothesis tests are performed. Single-label detection can miss mixed-language content; technical prose and unsupported languages can be misclassified. Thresholds are heuristic and scores are not calibrated accuracy probabilities.

Repositories excluded from adjusted means (no classified skills): Python: 54, TypeScript: 53, JavaScript: 16, Shell: 13, HTML: 11, Rust: 7, Go: 5, C#: 2, Java: 1, PowerShell: 2, Other: 21, No language: 6.

## Descriptive observations

English is the majority language in every group. Among the named programming languages, the English share of repository–hash pairs ranges from 80.18% (Java) to 93.08% (Rust), a spread of 12.90 percentage points; mean repository English shares range from 81.86% to 93.24%. The most common non-English language is zh in every group. Java (111 pairs), PowerShell (119 pairs) have fewer than 200 repository–hash pairs, so a few repositories can move their percentages by several points. The largest difference between the pair-weighted and repository-weighted English shares is in HTML (88.75% versus 82.84%). Its largest repository, majiayu000/claude-skill-registry-data, contributes 1300 of 2534 pairs (51.30%) and has 89.92% English skills. Where the two summaries disagree, a few large repositories drive the pair-weighted figure, so neither summary alone establishes that a programming-language community favors a natural language.
