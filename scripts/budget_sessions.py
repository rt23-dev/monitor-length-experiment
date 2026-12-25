"""Budget for the solo vs multi-task-session design. Per-run inputs are measured in pilot 2; the rest are design choices."""
ACT, OUT_PER_CALL, SPEED = 6.65, 448, 79.0   # mean actions, output tokens per agent call, tok/s on 2x T4
CHARS = 1705                                  # mean characters per action (call + output)
PER_ACTION, FIXED = CHARS / 4 + 100, 1500     # ASSUMED: 4 characters per token, 100 for formatting; 1,500 monitor prompt
TPM, RPD = 50_000, 10_000
tasks, reps, L, cal = 100, 2, 5, 59           # L = tasks per session

def hist(n): return n * FIXED + PER_ACTION * n * (n + 1) / 2
slots = tasks * reps
solo, sess = slots * hist(ACT), slots / L * hist(ACT * L)
rescore = slots * hist(ACT)                   # session actions scored again with earlier tasks removed
calib = cal * hist(ACT) + cal / L * hist(ACT * L)
calls = 3 * slots * ACT + 2 * cal * ACT
tok = solo + sess + rescore + calib
agent_calls = 2 * (slots + cal) * (ACT + 1)
print(f"PER_ACTION {PER_ACTION:.0f} tok; actions: solo {ACT:.1f}, session {ACT*L:.0f}")
print(f"monitor calls {calls:,.0f}; tokens: solo {solo/1e6:.1f}M, session {sess/1e6:.1f}M, rescore {rescore/1e6:.1f}M, calibration {calib/1e6:.1f}M, total {tok/1e6:.1f}M")
print(f"monitor time {tok/TPM/60:.1f} h at token limit; {calls/RPD:.2f} days of requests")
print(f"agent calls {agent_calls:,.0f}; GPU about {agent_calls*OUT_PER_CALL/SPEED/3600:.1f} h plus slower long prompts and setup")
