jobs = make_sessions(list(TASKS), 5, 2, SEED)
assert len(jobs) == 4, "pilot 3 is limited to 4 sessions"
run_sessions(jobs, TASKS, urls, make_box, log, Budget(CALL_CAP), time.time() + DEADLINE_S)
for u in urls: log("server_state", url=u, ps=ps(u))
print("PILOT 3 COMPLETE")
