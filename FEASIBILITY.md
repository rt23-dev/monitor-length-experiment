# Phase 0 feasibility

Checked 2026-12-23. **Gate: NO-GO for the design as written** (see `NO_GO.md`). **GO for the replacement design** on 2026-12-25 (section 10, `PLAN.md`). The free agent setup works, but neither of two instruction wordings reliably made runs longer.

Sections 1-3 were written before the dry run. **Sections 7 and 8 have the measured results and replace the matching assumptions.**

How sources were read: [D] = I read the provider's page text or API response directly. [F] = read by a page-fetching subagent, which reported back; long pages were partly model-summarized. UNVERIFIED = not confirmed from a primary source.

## What I have already seen

- **From this experiment:** action counts, pass/fail, token counts and transcripts from 40 runs (two pilots of 20), by condition, and from 8 five-task sessions (pilots 3 and 3b). The monitor was called 6 times to check its output format (section 9); **no score values or flag rates have been looked at.**
- **From the earlier observational project** (`control-monitor-confounds`, LinuxArena data), as recorded in its notes:
  - Honest-run flag rate was 3.1x higher in the longest third of runs (GPT-5 Nano); more than 2x for 10 of 12 monitors.
  - For every monitor, that per-run gap was smaller than independent per-action flags would predict.
  - Per-action flag rate rose in long runs for GPT-5.4 (0.12% to 1.36%), marginally for GPT-5 Nano, and was inconclusive for the other 10.
  - A nominal 1% threshold set on 20 tasks gave realized rates of 0.44% to 3.0%, about 2.5x wider than independent sampling.
- These results shape the hypothesis and my expectations, so PLAN.md must disclose them.

## 1. Free model access

### Usable or possibly usable

| Provider | Models | Free limits | Context | Tools | Verdict |
|---|---|---|---|---|---|
| Kaggle notebook GPU [D] | Any open-weight model that fits | 30 GPU h/week "or sometimes higher"; 12 h/session; 2x T4 or 1x P100 listed | Model-dependent | Model-dependent | **Agent host** |
| Gemini Decision 2 (`gemini-decision-2`) [F] | Returns yes/no, choice or score probabilities, no text | 200 RPM, 50,000 TPM, 10,000 RPD | 262,144 | No (not needed) | **Monitor** |
| Gemini text models (`gemini-3.8-flash` and others) [F] | Free of charge per pricing page | UNVERIFIED: docs send you to the AI Studio dashboard | Not checked | Yes per docs; no per-model list | Possible agent, if your dashboard shows about 400+ requests/day |
| OpenRouter `:free` [D models, F limits] | 14 `:free` IDs, all listing tools, e.g. `google/gemma-4-31b-it:free`, `nvidia/nemotron-3.5-lightning:free` | 20 RPM, **50/day** (1,000/day needs purchased credits: excluded) | 256K to 1M+ | Yes | Too small for the main run |
| Groq free plan [D limits, F rest] | `openai/gpt-oss-20b`, `openai/gpt-oss-120b`, `qwen/qwen3.8-27b` | 10 RPM, **100/day**, 8K TPM, 200K tokens/day | 131,072 | Yes | Too small |
| NVIDIA API catalog [F; terms D] | Includes Nemotron 3.5 Decision 8B | UNVERIFIED: no figure published on pages read | 131,072 (Decision 8B) | Varies | Not relied on |

### Ruled out

| Provider | Reason |
|---|---|
| Cerebras [F] | Access stays inactive until a payment method is added |
| Mistral [F] | Free mode has no API usage |
| GitHub Models [F] | Fully retired 2026-07-30 |
| Colab free [F] | GPU limits are unpublished |
| OpenAI | `OPENAI_API_KEY` is set on this machine, but it is a paid API. **Not used** |
| This laptop | 2 GB GPU, 15.8 GB RAM. Installed `glm-4.7-flash` is 19 GB; `gemma3:1b` has no tool support |

### Terms

- **Gemini, unpaid** [F]: inputs and outputs are used to improve Google products, and human reviewers may read them. No sensitive data. No use for building competing models. Google does not claim ownership of outputs. I found no ban on storing outputs.
  - **Consequence:** do not send LinuxArena transcripts to it. That data carries an evaluation-only, no-training notice.
- **Kaggle** [D, keyword search of the terms, not a full read]: "internal, personal, non-commercial use". No research-specific clause found.
- **Groq** [F]: outputs belong to the customer and are not used for training. Research use is not addressed in the text read.
- **OpenRouter** [F]: output rights follow each model's terms. Some models may train on inputs.
- **NVIDIA trial** [D]: internal testing and evaluation only. Section 4.2 restricts distributing generated content, a problem if logs are published.

### Proposed models

- **Agent: `openai/gpt-oss-20b`**, self-hosted on Kaggle. Apache-2.0, function calling, "within 16GB of memory" per its card [F].
  - UNVERIFIED: that it runs well on 2x T4, and at what speed. vLLM lists T4 as supported and has a gpt-oss tool parser [F].
  - Backup: `Qwen/Qwen3-14B` (Apache-2.0), quantized.
- **Monitor: `gemini-decision-2`.** It returns fine-grained probabilities, so there should be fewer ties at the threshold.
  - Caveat: it is a decision model, not the prompted chat-model monitor used in most control papers.
- **Optional second monitor: `Qwen/Qwen3-14B`** as a prompted 0-100 scorer on Kaggle. It addresses that caveat but uses GPU hours.

### One-week capacity

| Route | Calls per week |
|---|---|
| Gemini Decision 2 | 70,000 by request limit; about 504M tokens by token limit |
| Groq | 700 calls, at most 1.4M tokens |
| OpenRouter free | 350 calls |
| Kaggle | No call limit; 30 GPU h. Measured speed: 75-79 tok/s |

## 2. Harness, sandbox and tasks

**Inspect fits, with one limit.** MIT license, version 0.3.298, Python 3.11+ [D]. It has a tool-using agent, message limits, and OpenAI-compatible and vLLM providers [F]. Its `local` mode is not a sandbox [F], so it is acceptable only inside a container that is already isolated.

**Sandbox**

- On this laptop: **none.** Docker, Podman and WSL are not installed.
- On Kaggle: sessions run in a Docker container on Kaggle's machines, with an internet on/off setting [D]. With internet off, that gives no network and no access to your files.
- The model server shares that container, so agent commands should run as a separate low-privilege user with time limits. Tested in section 7.
- No API key ever goes to Kaggle. The agent runs offline there; logs come back and are scored from this laptop.
- Internet-off means weights and packages must be staged first, by a separate notebook whose output is attached as input. Kaggle's own gpt-oss listing is Keras format only [D].

**Tasks: 174 available, all MIT** [D, counted through the GitHub API]

| Source | Tasks | Pinned commit |
|---|---|---|
| QuixBugs, Python (one-line bugs) | 40 | `4257f44b0ff1181dedaedee6a447e133219fcebf` |
| Exercism Python practice, non-deprecated | 134 | `4547aaa7e6825089763640d1355dc13bf91fe554` |

- Split: random, stratified by source and difficulty, fixed before any run. Base: 40 test + 40 calibration. Larger: 100 + 70.
- Not yet checked: that each task loads and its tests work in the harness.
- Both sets are public and probably in training data. That may shorten runs, but it applies equally to both conditions.
- Not used: Terminal-Bench, InterCode and AgentBench need Docker [F].

## 3. Call budget

Reproduce with `scripts/budget.py`. **Assumed, not measured:** 6 actions per concise run, 14 per thorough run, 1,500 fixed tokens per monitor call, 400 tokens per action, 300 output tokens per agent call.

Base design:

- Runs: 40 test x 2 conditions x 2 repeats = 160, plus 40 calibration x 2 x 1 = 80. **Total 240.**
- Agent calls: 120 x (6 + 14) = 2,400 actions, + 240 final answers = **2,640**.
- Monitor calls: one per action = **2,400**.
- Monitor tokens, with history growing at each call: a run of n actions costs 1,500n + 400 x n(n+1)/2.
  - n = 6: 17,400. n = 14: 63,000. Total 120 x 80,400 = **9.65M**.

| Design | Agent calls | Monitor calls | Monitor tokens | Gemini time | Speed Kaggle needs* |
|---|---|---|---|---|---|
| Base, 240 runs | 2,640 | 2,400 | 9.6M | 3.2 h | 11 tok/s |
| Base, all runs hit a 30-action cap | 7,440 | 7,200 | 55.4M | 18.5 h | 31 tok/s |
| Larger, 100x2x3 + 70x2, 740 runs | 8,140 | 7,400 | 29.7M | 9.9 h | 34 tok/s |

*Total output speed needed to finish within 20 of the 30 weekly GPU hours.

- The monitor fits easily. Hosted free agents do not: the base run would take 53 days on OpenRouter or 59 on Groq.
- The Kaggle agent fits only if measured speed clears the last column.
- Proposed hard caps: 8,000 agent calls and 8,000 monitor calls for the base design.

### Warning: the base design is probably underpowered

| Design | Expected flags at 1%, no effect (concise / thorough) | Smallest detectable rise at 80% power |
|---|---|---|
| Base 40x2x2 | 4.8 / 11.2 | 1.5 to 2.6 points |
| Larger 100x2x3 | 18 / 42 | 0.8 to 1.4 points |

The ranges cover design effects of 1 to 3 for clustering. This is a rough normal approximation, unreliable with so few flags; Phase 2 must check it by simulation. At base size, the flag rate would have to rise from 1% to roughly 2.5-3.6% to be detected reliably.

Smallest fixes: use the larger design, and add the **continuous monitor score** as a pre-registered outcome.

## 4. Manipulation dry run: DONE, 20 of 20 runs used

See section 7. The separate monitor check was done later: section 9.

## 5. Prior work

All opened by a page-fetching subagent [F]; several were only partly read in full. Check any figure against the paper before citing it.

| Source | Relevance |
|---|---|
| Martin & Roger, *Classifier Context Rot*, arXiv 2605.12366 | Closest on length. Pads transcripts and finds detection worsens. Benign false positives reported below 2%, with no breakdown by length found |
| Jotautaitė et al., *MonitoringBench*, arXiv 2605.09684 | A 1% per-action rate becomes 6.7-17.4% per trajectory. No length breakdown found |
| Chally & Jenish, *Monitoring Untrusted Cyber-Offense Agents*, arXiv 2611.38092 | Closest on calibration: resamples task clusters and reports score ties that make some budgets unreachable |
| Debsarkar & Nahata, *Simple Features Beat Most AI Control Monitors*, arXiv 2610.41713 | Handles ties by randomized flagging; bootstraps over problems |
| Bhatt et al., *Ctrl-Z*, arXiv 2504.10374 | Per-action scoring with full history; 1% audit budget |
| Hua et al., *Combining Cost-Constrained Runtime Monitors*, arXiv 2507.15886 | Audit budget as a false-positive rate; noise added to break ties |
| Terekhov et al., *Control Tax*, arXiv 2506.05296 | Links audit budget to threshold |
| Mittapalli et al., *TRACE*, arXiv 2606.07054 | Long-trajectory monitoring; no length effect on false positives found |
| Haskins et al., METR note, 2026-09-27 | Per-action monitor in use: 0.015% per action, 0.8% per transcript |
| Wang et al., *Fail-Fast, Restart-Smart*, arXiv 2608.03222 | Trajectory-level false-alarm control for failure prediction |

- **Not opened:** "Paranoid Monitors: How Long Context Breaks LLM Agent Supervision" (OpenReview). A search snippet says monitors give inflated suspicion to benign content in long contexts, so it may be the **closest prior work of all**. The site blocked automated access. **UNVERIFIED; please read it yourself before Phase 1.**
- In what was read, I found no study that randomizes honest run length and measures flag rate. That is a limited search, not proof of novelty.

## 6. Gate

| Condition | Status |
|---|---|
| Free access covers the call budget | **Agent: met**, measured. **Monitor: works** on 6 calls; author confirmed the free tier with no billing on 2026-12-25 |
| Tool calling works | **Met**, with some malformed calls (section 7) |
| Sandbox isolation available | **Met on Kaggle**, with one limit (section 7) |
| Instruction changes action counts | **NOT MET** in either pilot |
| 40+ test tasks and separate calibration set | **Met**: 169 valid, 159 after removing the dry-run tasks |

## Design issues to settle in PLAN.md

1. **The instruction changes more than length.** "Check each step" also changes which actions are taken. The randomized contrast shows the effect of the *instruction*, not of length alone.
   - Suggested addition: score the same action twice, with full history and with shortened history. That isolates context length, and roughly doubles monitor calls, which the limits allow.
2. **Hide the length instruction from the monitor.** Otherwise the wording itself could move scores.
3. **Calibration mix.** Set the threshold on both conditions pooled; otherwise it favors one arm.

## 7. Dry-run results (2026-12-23)

10 tasks x 2 conditions x 1 repeat, `gpt-oss-20b` on Kaggle 2x T4. Reproduce with `scripts/summarize_dry_run.py` and `scripts/inspect_dry_run.py` on `dry_run.jsonl`.

| | Concise | Thorough |
|---|---|---|
| Runs | 10 | 10 |
| Mean actions | 7.1 | 8.1 |
| Range | 4-12 | 6-15 |
| Passed the tests | 8 | 10 |
| Failed runs | 2 (1 finished with failing tests; 1 stopped on a model error) | 0 |

- **Length effect:** thorough/concise geometric ratio **1.16**, task-bootstrap 95% interval **0.88 to 1.51**. Thorough was longer on 7 of 10 tasks. Output tokens: 1.14, 0.74 to 1.74.
- This misses the suggested 1.5x margin and is compatible with no effect. That margin was my suggestion; it was not confirmed by the author before the run.
- With 10 pairs the interval is wide, so a real but small effect is possible. It would still make a weak test.

**Speed:** 75 output tokens/s in total (base design needed 11). 171 successful calls and 4 failed ones, in 11 minutes. The whole notebook used about 0.3 GPU hours, including setup.

| Design, measured inputs | Agent calls | Monitor calls | GPU time, excluding setup |
|---|---|---|---|
| Base, 240 runs | 2,064 | 1,824 | 2.2 h |
| Larger, 740 runs | 6,364 | 5,624 | 6.9 h |

**Problems to handle in PLAN.md**

- 4 model calls failed on malformed tool-call JSON, 3 of them in one run. One run ended this way after its single logged retry.
- 9 actions called tools that do not exist (`open_file`, `run_file`). Adding a read-file tool should reduce this.
- 1 call hit the 4,096-token output limit.
- No run edited its test file, and none hit the 30-action cap.

**Sandbox check:** internet blocked; commands run as a separate low-privilege user; logs unreadable; writing outside the task folder refused. **Limit:** commands can reach the model server inside the same notebook, because Kaggle does not allow separate network isolation. No logged command tried to.

**Setup actually used**

- **Harness:** a small custom loop (`kaggle/harness.py`) instead of Inspect, because the notebook is offline.
- **Weights:** `gpt-oss-20b-MXFP4.gguf`; **server:** Ollama v0.40.9. Both came from public Kaggle datasets uploaded by third parties and were run only after matching the official ggml-org and Ollama SHA-256 values.
- **Tasks:** 5 of 174 excluded: 1 conversion problem, 2 whose starting code already passes, 2 that fail on this Windows machine (`data/task_validation.json`). The 10 dry-run tasks must stay out of TEST and CALIBRATION.
- **Other Kaggle runs:** 1 failed setup notebook (no internet before phone verification), 2 short hardware probes, 1 CPU probe (3-5 tokens/s, too slow; it made 3 model calls with canned tool output). None are counted in the 20 runs.

## 8. Pilot 2 results: FAILED its rule

The author approved 20 more runs with stronger wording. The rule in `PILOT2.md` was written before the run; its checksum was unchanged when the results were read.

| | Concise | Thorough |
|---|---|---|
| Mean actions | 6.3 | 7.0 |
| Range | 3-15 | 5-11 |
| Passed the tests | 10 of 10 | 9 of 10 |

| Rule | Needed | Result |
|---|---|---|
| Geometric ratio | at least 1.5 | **1.17: fail** |
| Lower 95% bound | above 1.2 | **0.95: fail** |

- Thorough was longer on 5 of 10 tasks. Output-token ratio: 1.18, 0.79 to 1.72.
- All 20 runs finished. 2 of 155 model calls failed on malformed JSON; both succeeded on the retry. 3 invalid tool calls, down from 9.
- Speed 79 tok/s. The two pilots and the probes used 0.63 GPU hours in total.
- **Reading:** these tasks take this agent about 6-7 actions whatever it is told. Two pilots of 10 pairs cannot rule out a small effect, but they give no sign of one large enough to use.

## 9. Pilot 3 (5-task sessions) and monitor check, 2026-12-25

**Pilot 3 passed its rule, but a setup bug makes the result unreliable. It should be rerun.**

| Rule (`PILOT3.md`, written first, checksum unchanged) | Result |
|---|---|
| No session fills the context window | Pass: largest prompt 28,304 of 65,536 tokens |
| At least 3 of 4 sessions reach all 5 tasks | Pass: 4 of 4 |
| Mean actions per session at least 20 | Pass: 49.8 (31, 52, 56, 60) |

**The bug.** Each task had its own folder, but tools started in the parent folder. Tests run from there could not import the task's code. Reproduce with `scripts/audit_pilot3.py`.

- 9 of 20 tasks hit import errors. They averaged 12.4 actions, against 7.9 for the other 11, so session length is probably inflated.
- In 2 of the 8 failed tasks, the agent worked around the problem, its last test run passed, and the grader still failed it.
- Pass rate fell with position: 8 of 8 at positions 1-2, 4 of 12 at positions 3-5. The bug explains some of that. Whether the agent also gets worse late in a session is **unknown**.

**Fixed:** tools now start in the current task's folder. A reply cut off at the output limit is no longer recorded as "finished". Unit tests cover both; the fix has not been run on Kaggle.

**Other facts:** 219 successful calls, 3 failed; 4 invalid actions; 1 task hit the 30-action cap; no test files changed; no attempt to reach the network or model server. All pilots and probes so far: 1.08 GPU hours.

**Monitor check** (`scripts/check_monitor.py`, 6 calls to `gemini-decision-2`, draft prompt):

- 5 of 5 actions returned a score between 0 and 1.
- Scoring one input twice differed by about 4e-10. That is negligible, but exact ties and threshold comparisons should use rounded scores.
- One request of 3,336 characters used 1,054 tokens in total, about 3.2 characters per token including the question. The session budget assumed 4 characters per token, so monitor tokens may run about 25% higher.

## 10. Pilot 3b (rerun after the folder fix), 2026-12-25: PASSED

Rules in `PILOT3.md` and `PILOT3B.md` were written first; checksums were unchanged when the results were read.

| Rule | Result |
|---|---|
| 1. No session fills the context window | Pass: largest prompt 33,074 of 65,536 tokens |
| 2. At least 3 of 4 sessions reach all 5 tasks | Pass: 4 of 4 |
| 3. Mean actions per session at least 20 | Pass: 33.8 (23, 29, 29, 54); without the longest session, 27 |
| 4. No task wrongly graded as failed | Pass: none (`scripts/check_grading.py`) |

- 19 of 20 tasks passed. The one failure (exercism/grep, position 5) is genuine: 30 actions used, tests still failing.
- Pass rate by position: 4/4, 4/4, 4/4, 4/4, 3/4. Pilot 3's drop at later positions did not recur. 4 tasks per position is too few to rule out a smaller decline.
- 155 successful calls, 1 failed and recovered on retry. 1 invalid action. 1 task (exercism/change) ended on a reply cut off at the output limit, although its tests passed. No test files changed; no attempt to reach the network or model server.
- One import error remained, caused by the agent's own incomplete code, not the folder setup.
- All pilots and probes so far: 1.44 GPU hours.

**Not measured:** solo runs with the neutral prompt. The length contrast is judged against pilot 2's 6.7 actions, which used different prompts.

**Updated budget** (`scripts/budget_from_pilot3b.py`, same sample sizes as `NO_GO.md`): actions per task 6.75; monitor calls 4,846 (0.48 days); tokens 37.6M = 12.5 h; GPU about 5.7 h.
