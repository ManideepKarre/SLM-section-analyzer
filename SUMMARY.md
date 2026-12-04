# Summary (one page, no programming needed)

## What this is

A small program that reads **one section of a research paper** (for example the Methods) and writes a short
review: a summary, the strengths, the problems with how serious each one is, and suggestions. For every point it
quotes the exact sentence from the paper it is based on, and the program checks that the quote really is in the
paper. It uses a **small AI model that runs on an ordinary computer**, with no graphics card, no internet and no
per-use fee. We compared it with what Scivalon uses today, OpenAI's **GPT-4o mini**, on the same 16 paper
sections.

## Demo

**Video (unlisted): https://youtu.be/yCeP_gcrEzU.** It shows the program running on an ordinary Windows laptop with
the small model (Qwen3-4B), offline. There, one short section took about 1.5 minutes.

## The question

Can a small model on a normal computer cut the cost of these reviews by at least 80% and still be reliable?

## The answer

**The quality is close. Cost: about $0 per review for Scivalon when it runs on the customer's device.**

- **Cost:** about **$0 per review for Scivalon when it runs on the customer's device**: no API bill and no
  server. On a rented server or counting the customer's electricity it is not cheaper than GPT-4o mini; see
  [REPORT.md section 3](REPORT.md#3-results).
- The best small model (**Qwen3-4B**) quotes the paper as accurately as GPT-4o mini, gives the same answer every
  time, and an independent AI judge rated its reviews higher. But it raises more points that are simply wrong
  (mostly "X is missing" when the paper does say X), and it catches fewer hidden problems.
- It takes about **3 minutes per section** on a normal processor; GPT-4o mini takes 8 seconds, because it runs on
  GPUs in OpenAI's data centres that serve many requests at once.

## Five key numbers

| | Small model (Qwen3-4B) | GPT-4o mini |
|---|---|---|
| Quotes copied word for word | **94.7%** | 94.7% |
| Hidden test problems found | 62.5% | **75%** |
| Same section 25 times → identical review | **25 of 25** | not tested |
| Time per section | 191 s | **7.6 s** |
| Cost per 1,000 sections | **$0 for Scivalon on the customer's device** | $0.59 |

Two more honest results: an attempt to make the small model catch more problems worked on the examples it was
tuned on (5/8 → 8/8) but much less on new text (0/12 → 2/12). On **chemistry** papers, Scivalon's focus, its
quote accuracy drops to 72% (GPT-4o mini: 93%), because it rewrites chemical notation.

## Recommendation

- Use the small model where **privacy or offline use** matters (unpublished manuscripts, customers who don't want
  text sent to a cloud service) and a few minutes per section is fine, ideally on the customer's own device.
- Keep GPT-4o mini where **cost per review** is what counts. On a normal processor the small model doesn't beat it.
- To reach the −80% target: run the small model on a graphics card or faster hardware, make its reviews shorter,
  and fine-tune it on reviewed examples, especially chemistry text.

## Where to find the details

- [REPORT.md](REPORT.md): full results, cost calculation, improvement attempt, repeatability, limitations
- [docs/FAILURE_CASES.md](docs/FAILURE_CASES.md): real examples of what went wrong and why
- [docs/MODEL_SELECTION.md](docs/MODEL_SELECTION.md): which models were tried and why
- [docs/GLOSSARY.md](docs/GLOSSARY.md): the technical terms explained
- [EXPERIMENT_LOG.md](EXPERIMENT_LOG.md): the project journal, every step and every mistake in order
- [README.md](README.md): how to install it, run the demo and repeat the tests
