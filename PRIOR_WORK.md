# Prior work

**How each source was checked**
- **Record**: title, authors, date and abstract read directly from arXiv on 2026-12-26.
- **Text**: detail that is not in the abstract. It was read in the paper by a page-fetching assistant in December 2026, not by the author. Check it in the paper before citing it.

| Source | Date (v1) | From the abstract | From the text (check before citing) |
|---|---|---|---|
| Martin & Roger, *Classifier Context Rot: Monitor Performance Degrades with Context Length*, [arXiv 2605.12366](https://arxiv.org/abs/2605.12366) | 2026-05-12 | Frontier models used as monitors miss subtly dangerous actions 2x to 30x more often after 800K tokens of benign activity than when the action stands alone | Benign false positives below 2%; no breakdown by length found |
| Jotautaitė et al., *MonitoringBench*, [arXiv 2605.09684](https://arxiv.org/abs/2605.09684) | 2026-05-10 | 2,644 attack trajectories for testing coding-agent monitors; some monitors fail to calibrate suspicion scores | A 1% per-action rate becomes 6.7-17.4% per trajectory; no length breakdown found |
| Chally & Jenish, *Monitoring Untrusted Cyber-Offense Agents*, [arXiv 2611.38092](https://arxiv.org/abs/2611.38092) | 2026-11-26 | 300 episodes on 25 task clusters; with numeric anchors in the rubric, the finest reachable false-positive rate is 0.83-0.99 for some monitors | Resamples task clusters |
| Debsarkar & Nahata, *Simple Features Beat Most AI Control Monitors*, [arXiv 2610.41713](https://arxiv.org/abs/2610.41713) | 2026-10-30 | Simple code features outrank 20 of 24 open-weight models prompted as monitors on a standard dataset | Randomized flagging for ties; bootstrap over problems |
| Bhatt et al., *Ctrl-Z: Controlling AI Agents via Resampling*, [arXiv 2504.10374](https://arxiv.org/abs/2504.10374) | 2025-04-14 | First control evaluation in an agent environment; 257 multi-step tasks | Scores each action with full history; 1% audit budget |
| Hua et al., *Combining Cost-Constrained Runtime Monitors for AI Safety*, [arXiv 2507.15886](https://arxiv.org/abs/2507.15886) | 2025-07-19 | Combines monitors under an average-case budget | Audit budget as a false-positive rate; noise added to break ties |
| Terekhov et al., *Control Tax: The Price of Keeping AI in Check*, [arXiv 2506.05296](https://arxiv.org/abs/2506.05296) | 2025-06-05 | Links classifier performance and auditing budgets to safety and cost | Links audit budget to threshold |
| Mittapalli et al., *TRACE*, [arXiv 2606.07054](https://arxiv.org/abs/2606.07054) | 2026-06-05 | Monitoring of long agent trajectories on ten SHADE-Arena task domains | No length effect on false positives found |
| Wang et al., *Fail-Fast, Restart-Smart*, [arXiv 2608.03222](https://arxiv.org/abs/2608.03222) | 2026-08-04 | Predicts failing runs at target false-positive rates of 5% and 25% | Controls false alarms per trajectory |
| Haskins et al. (METR), *Implementing and Evaluating a Basic Per-Action Monitor for Safer Evals*, [research note](https://metr.org/notes/2026-09-27-implementing-a-basic-blocking-action-monitor/) | 2026-09-27 | No abstract; page opened directly on 2026-12-26 | Confirmed on the page: about 0.015% of actions and 0.8% of transcripts flagged in live use (758,538 actions, 13,147 transcripts). Projects review load from the number of actions per run, and says false positives can cluster within a run |

## Closest prior work: Paranoid Monitors
Yang, Muhamed, Diab & Smith (Carnegie Mellon), *Paranoid Monitors: How Long Context Breaks LLM Agent Supervision*, CAO Workshop at ICLR 2026 (OpenReview). The full PDF, supplied by the author of this repo, was read on 2026-12-26.

**What they did:** took ShadeArena bank-transfer transcripts, lengthened them to 50k+ tokens by inserting email and file searches, and had seven Claude models score each whole transcript from 1 to 5. Each malicious transcript has a benign twin.

**What they claim:** standard monitors become "paranoid" past about 30k tokens, and the malicious-minus-benign score gap shrinks toward zero.

**What their raw-score figures show for benign transcripts** (Figures 4-10, baseline monitor, read by eye):

| Monitor | Benign score as length grows |
|---|---|
| Opus 4, Sonnet 4 | Rises in most panels, mainly past 30k tokens |
| Sonnet 4.5 | Dips, then returns to about its shortest-length level. In C1 the gap closes mostly because malicious scores fall |
| Haiku 4.5, Sonnet 3.5 | Mixed, small changes |
| Haiku 3.5, Opus 4.5 | Roughly flat |

- The abstract says benign transcripts score higher than malicious ones past 30k tokens. In the plotted averages they are mostly about equal or lower.
- No intervals, tests, thresholds or flag rates are reported.

| | Paranoid Monitors | This experiment |
|---|---|---|
| Longer runs come from | Inserted filler events | An agent really doing five tasks in a row |
| Unit scored | Whole transcript, 1-5 | Each action, 0-1 |
| Outcome | Mean score and score gap | Flag rate at a threshold set on short runs |
| Same action with and without earlier history | No | Yes (arm B against arm C) |
| Domain and monitor | Bank transfers, seven Claude models | Coding tasks, one Gemini model |
| Lengths | Up to 50k+ tokens | Session inputs: median about 8,000 tokens, 90th percentile about 22,000, 3.5% above 30,000 (batches 0 and 1, estimated as characters / 3) |

The last row is a limit of this experiment: a null result here would not contradict theirs.

## Added after the review on 2026-12-26

| Source | Date | What was read | Relevance |
|---|---|---|---|
| *Catching split attacks across compactions in long-context coding agents*, [LessWrong](https://www.lesswrong.com/posts/s9fmXPbbsBbBK6TZi/catching-split-attacks-across-compactions-in-long-context) | 2026-10-19 (date from the review assistant) | Appendix A and the threshold passage, opened directly | **Close to the main question.** Thresholds set to flag 5% of 108 shorter honest sessions flagged between 0% and 41% of 30 long honest sessions. Whole sessions, not randomized |
| Han, Yan & Zhang, *More Rejective, Not More Discriminative*, [arXiv 2608.23941](https://arxiv.org/abs/2608.23941) | 2026-08-25 | Abstract | **Close to B against C.** Pre-registered, with matched clean twins. False rejections rise as one call reviews more actions. Varies the review unit, not earlier-task history |
| Gao, *From Probe Scores to Alarm Policies*, [arXiv 2610.04575](https://arxiv.org/abs/2610.04575) | 2026-10-03 | Abstract | Thresholds need enough independent negative units, a tie-safe rule and transfer to deployment. Activation probes, not LLM monitors |
| Shtepel et al., *Implementation Matters in Monitorability Evaluations*, [arXiv 2612.00347](https://arxiv.org/abs/2612.00347) | 2026-11-30 | Abstract | Evaluation details change conclusions; many evaluations contain "false, false positives". UNVERIFIED: the review assistant reports a length-only monitor in Appendix B.5 |

## Gap this experiment addresses
**Do not claim to be the first to study length and suspicion of benign runs.** Paranoid Monitors did that. In what was opened, nothing randomizes the same tasks to solo or multi-task sessions and measures the per-action flag rate at a fixed threshold. The search was limited, so this is not proof of novelty.
