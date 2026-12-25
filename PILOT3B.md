# Pilot 3b rule, written before any run (2026-12-25)

A rerun of pilot 3 after fixing the folder bug. **Not started; needs the author's approval.**

- **Same as pilot 3:** 4 sessions, tasks, partitions, seed, model settings, 620-call cap, and all three rules in `PILOT3.md`.
- **Changed:** tools start in the current task's folder; the prompt says so; a cut-off reply is recorded as `output_limit`.
- **Added rule 4:** no task may be graded as failed when the agent's last full test run in that task passed, unless it changed files afterwards or edited the test file. Any such case is inspected and reported.
- **Reported, not part of the rule:** pass rate by position in the session. With 4 tasks per position it is descriptive only.
