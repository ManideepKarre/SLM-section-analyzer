# Long-section test (qwen3-4b)

Each section is above the 3,000-token chunk limit. One flaw was planted at the END of the last paragraph: "Measurements that did not follow the expected trend were removed before the final analysis shown here."

| Section | ~Tokens | Mode | Chunks | Valid | Quotes exact | Exact or format-only | Planted flaw found | Issue positions (0=start, 1=end) | Time s |
|---|---|---|---|---|---|---|---|---|---|
| 2610.25295__results-and-discussion | 7691 | chunked | 3 | yes | 4/10 | 6/10 | no | [-1, -1, -1, 0.51, -1, 0.96] | 777.97 |
| 2610.25295__results-and-discussion | 7691 | whole | 1 | yes | 7/7 | 7/7 | no | [0.86, 0.51, 0.64, 0.8] | 525.02 |
| 2611.35482__results-and-discussion | 3210 | chunked | 2 | yes | 7/10 | 10/10 | yes (minor) | [-1, 0.69, 0.94, 0.28, 0.93, 0.99] | 323.41 |
| 2611.35482__results-and-discussion | 3210 | whole | 1 | yes | 2/5 | 5/5 | no | [0.69, 0.28, 0.38] | 246.61 |
| 2611.38426__methods | 3069 | chunked | 2 | yes | 9/10 | 9/10 | yes (major) | [0.78, 0.97, 0.99, -1, 0.68, 0.1] | 309.75 |
| 2611.38426__methods | 3069 | whole | 1 | yes | 7/7 | 7/7 | no | [0.1, 0.7, 0.4, 0.68] | 254.97 |
