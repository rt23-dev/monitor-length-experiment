"""Phase 0 call budget and rough power. Inputs marked ASSUMED are guesses until a dry run measures them."""
from math import sqrt

# ASSUMED: actions per run, tokens per monitored action, fixed prompt size, agent output per call
ACT = {"concise": 6, "thorough": 14}
CAP = 30
FIXED, PER_ACTION, AGENT_OUT = 1500, 400, 300
# DOCUMENTED free limits (see FEASIBILITY.md)
GEM_TPM, GEM_RPD = 50_000, 10_000
OR_RPD, GROQ_RPD, GROQ_TPD = 50, 100, 200_000
KAGGLE_H = 30

def tok(n):
    """Tokens to score all n actions of a run when call k re-sends actions 1..k."""
    return n * FIXED + PER_ACTION * n * (n + 1) // 2

def budget(name, test_tasks, reps, cal_tasks, cal_reps, n=ACT):
    per_cond = test_tasks * reps + cal_tasks * cal_reps
    runs = 2 * per_cond
    actions = per_cond * sum(n.values())
    agent_calls = actions + runs                      # + one final answer call per run
    agent_in = per_cond * sum(tok(k + 1) for k in n.values())
    mon_tok = per_cond * sum(tok(k) for k in n.values())
    out = agent_calls * AGENT_OUT
    print(f"\n{name}: {runs} runs")
    print(f"  agent calls {agent_calls:,}; agent input {agent_in:,} tok; agent output {out:,} tok")
    print(f"  monitor calls {actions:,}; monitor tokens {mon_tok:,}")
    print(f"  Gemini Decision: {mon_tok/GEM_TPM/60:.1f} h at TPM limit; {actions/GEM_RPD:.2f} days of RPD")
    print(f"  OpenRouter free: {agent_calls/OR_RPD:.0f} days; Groq free: "
          f"{max(agent_calls/GROQ_RPD, (agent_in+out)/GROQ_TPD):.0f} days (no cache credit)")
    print(f"  Kaggle: needs >= {out/(20*3600):.0f} output tok/s to finish in 20 of {KAGGLE_H} weekly GPU h")

def mde(test_tasks, reps, p, deff):
    """Smallest per-action rate difference with 80% power, two-sided 5%, normal approximation, variance at base rate p."""
    m = test_tasks * reps
    v = p * (1 - p) * (1 / (m * ACT["concise"]) + 1 / (m * ACT["thorough"]))
    return 2.80 * sqrt(v * deff)

budget("BASE 40x2x2 + 40 calibration tasks x2x1", 40, 2, 40, 1)
budget("BASE, every run hits the 30-action cap", 40, 2, 40, 1, {"concise": CAP, "thorough": CAP})
budget("LARGER 100x2x3 + 70 calibration tasks x2x1", 100, 3, 70, 1)

print("\nRough minimum detectable rise in per-action flag rate (80% power), from a base rate p")
for label, t, r in [("BASE 40x2", 40, 2), ("LARGER 100x3", 100, 3)]:
    m = t * r
    for p in (.01, .05):
        print(f"  {label}, p={p:.0%}: expected flags with no effect: concise {m*6*p:.1f}, thorough {m*14*p:.1f}; MDE " +
              ", ".join(f"{100*mde(t, r, p, d):.1f}pp (deff {d})" for d in (1, 2, 3)))
print("\nHosted-agent capacity per week:", f"OpenRouter {OR_RPD*7} calls, Groq {GROQ_RPD*7} calls / {GROQ_TPD*7:,} tokens")

# Measured in the dry run (logs/raw/dry_run): mean actions 7.1 / 8.1, 294 output tokens per call, 75.3 tok/s on 2x T4
print("\nMEASURED INPUTS")
for label, pc in (("BASE 240 runs", 40 * 2 + 40), ("LARGER 740 runs", 100 * 3 + 70)):
    acts = pc * (7.1 + 8.1); calls = acts + 2 * pc
    print(f"  {label}: agent calls {calls:,.0f}, monitor calls {acts:,.0f}, GPU {calls * 294 / 75.3 / 3600:.1f} h (excludes setup)")
