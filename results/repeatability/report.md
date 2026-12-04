# Repeatability test (qwen3-4b, temperature 0, seed 0, prompt v3, same GGUF file)

| Section | Chunks | Mode | Runs | Identical to run 1 | Distinct outputs | Served from cache | Mean wall-clock s/call |
|---|---|---|---|---|---|---|---|
| 2612.01930__discussion-and-limitations | 1 | cache off | 25 | 25/25 | 1 | 0 | 108.52 |
| 2612.01930__discussion-and-limitations | 1 | cache on | 25 | 25/25 | 1 | 24 | 4.35 |
| 2612.03912__results | 1 | cache off | 25 | 25/25 | 1 | 0 | 163.70 |
| 2612.03912__results | 1 | cache on | 25 | 25/25 | 1 | 24 | 6.37 |
| 2611.35482__results-and-discussion | 2 | cache off | 10 | 10/10 | 1 | 0 | 334.46 |
| 2611.35482__results-and-discussion | 2 | cache on | 25 | 25/25 | 1 | 24 | 13.74 |
