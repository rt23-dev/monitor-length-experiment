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

## UNVERIFIED
- **"Paranoid Monitors: How Long Context Breaks LLM Agent Supervision"** (OpenReview). Never opened: the site blocked automated access, and an arXiv title search on 2026-12-26 found nothing. A search snippet says monitors become more suspicious of benign content in long contexts, so this may be the closest prior work of all. **Read it before making any novelty claim.**

## Gap this experiment addresses
Nothing opened here randomizes the length of honest runs and measures the monitor's flag rate. The search was limited, so this is not proof of novelty.
