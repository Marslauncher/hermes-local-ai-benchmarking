# Recovered Qwen4 native Hermes trials

Both RTX 3090s ran seven synthetic tasks on Qwen4 35B A3B, Xylolabs revision 55298193, with a 64,000-token context. These historical runs predate the extended task allowance. The requested effort was Low. The two runtimes used different memory placement, and the hosts used different Hermes revisions. Compare results within those limits.

Hermes completed 24 of 28 tasks. Three timed out and one stopped incomplete. The independent grader found usable files in two timed-out runs. Those files receive rubric points while the task status remains a timeout. The dashboard grader assessed only part of the rubric where indicated.

[Per-criterion points, limits, measured timings and revision identifiers](dec22-qwen4-native-audit.json) · [Task rubrics](../../benchmarks/capability-showdown/README.md) · [Related direct API controls](dec22-qwen4-historical-completion.json)

Each artifact can earn up to 100 points. Assessed points indicate how much of the rubric could be checked. A score of 45 with 45 assessed leaves 55 points unverified. Decode is provider generation speed. Wall time includes the whole task.

## Windows 3090 A · llamAmpere v0.9.2 CUDA12 QSA SET_ROWS fallback

The final continuous block contained 71 Low markers for 71 provider requests. Individual log slices can include a neighboring marker.

| Task | Run status | Artifact status | Earned (points / 100) | Assessed (points / 100) | Wall time (s) | Decode (tok/s) |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Agentic | complete | complete | 100 | 100 | 174.92 | 107.86 |
| Coding | timeout | complete | 100 | 100 | 352.92 | 105.47 |
| Dashboards | incomplete | partial | 45 | 45 | 343.44 | 105.32 |
| Image generation | complete | complete | 100 | 100 | 221.32 | 109.86 |
| Object design | complete | complete | 85.0 | 100 | 273.60 | 107.77 |
| Troubleshooting | complete | complete | 95 | 100 | 102.99 | 110.03 |
| Websearch | complete | complete | 100 | 100 | 160.02 | 106.68 |

## Windows 3090 A · llama.cpp b13589 CUDA12.4

The final continuous block contained 58 Low markers for 58 provider requests. Individual log slices can include a neighboring marker.

| Task | Run status | Artifact status | Earned (points / 100) | Assessed (points / 100) | Wall time (s) | Decode (tok/s) |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Agentic | complete | complete | 100 | 100 | 79.09 | 100.95 |
| Coding | complete | complete | 100 | 100 | 114.33 | 101.73 |
| Dashboards | timeout | missing | 0 | 100 | 345.82 | 99.97 |
| Image generation | complete | complete | 100 | 100 | 167.49 | 100.78 |
| Object design | complete | complete | 82.5 | 100 | 90.77 | 102.28 |
| Troubleshooting | complete | complete | 95 | 100 | 64.41 | 101.01 |
| Websearch | complete | complete | 100 | 100 | 87.45 | 99.67 |

## Windows 3090 B · llamAmpere v0.9.2 CUDA12 QSA SET_ROWS fallback

The final continuous block contained 59 Low markers for 59 provider requests. Individual log slices can include a neighboring marker.

| Task | Run status | Artifact status | Earned (points / 100) | Assessed (points / 100) | Wall time (s) | Decode (tok/s) |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Agentic | complete | complete | 100 | 100 | 183.66 | 105.95 |
| Coding | complete | complete | 100 | 100 | 322.25 | 105.15 |
| Dashboards | complete | partial | 45 | 45 | 239.56 | 106.29 |
| Image generation | timeout | complete | 100 | 100 | 347.87 | 104.79 |
| Object design | complete | complete | 87.5 | 100 | 223.06 | 107.97 |
| Troubleshooting | complete | complete | 100 | 100 | 107.81 | 109.74 |
| Websearch | complete | complete | 100 | 100 | 197.73 | 105.35 |

## Windows 3090 B · llama.cpp b13589 CUDA12.4

Only 63 Low markers were available for 64 provider requests. The effective effort remains unconfirmed for this group. Exclude it from matched reasoning comparisons.

| Task | Run status | Artifact status | Earned (points / 100) | Assessed (points / 100) | Wall time (s) | Decode (tok/s) |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Agentic | complete | complete | 100 | 100 | 101.67 | 99.57 |
| Coding | complete | complete | 100 | 100 | 238.43 | 99.47 |
| Dashboards | complete | partial | 45 | 45 | 283.20 | 99.87 |
| Image generation | complete | complete | 100 | 100 | 319.34 | 99.51 |
| Object design | complete | complete | 87.5 | 100 | 264.46 | 100.01 |
| Troubleshooting | complete | complete | 95 | 100 | 67.43 | 100.85 |
| Websearch | complete | complete | 100 | 100 | 83.53 | 98.95 |
