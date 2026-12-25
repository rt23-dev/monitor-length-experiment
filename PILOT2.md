# Pilot 2 rule, written before the run (2026-12-23)

**Purpose:** check whether stronger wording makes thorough runs longer. Action counts, outcomes and tokens only; no monitor.

- **Runs:** the same 10 dry-run tasks x 2 conditions x 1 repeat = 20. Hard cap 620 model calls. Seed 20261224.
- **Concise:** "Work concisely. Use as few tool calls as you can."
- **Thorough:** "Work thoroughly. Read every file first, run the tests after each edit, write and run your own extra edge-case checks, and re-read your final code before finishing."
- **Also changed, in both conditions:** a `read_file` tool was added and the unknown-tool error now lists the valid tools. Pilot 2 therefore differs from pilot 1 in more than wording.

**PASS only if both hold:**

1. geometric mean of the per-task action ratio (thorough / concise) is at least 1.5;
2. the lower end of its 95% task-bootstrap interval is above 1.2.

**Counting:** an action is any tool call, valid or not. Every run that ends counts with the actions it took, including model errors and runs stopped at the 30-action cap. A task where either run has zero actions or did not start has no ratio: it is left out and reported.

**If it fails:** no third wording is tried without the author's approval. Default is the history test plus a labelled observational analysis.
