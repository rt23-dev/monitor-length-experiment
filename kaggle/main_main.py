log("design", batch=BATCH, jobs=len(JOBS))
run_sessions(JOBS, TASKS, urls, make_box, log, Budget(CALL_CAP), time.time() + DEADLINE_S)
for u in urls: log("server_state", url=u, ps=ps(u))
print("BATCH COMPLETE")
