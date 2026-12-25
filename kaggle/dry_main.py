jobs = make_jobs(list(TASKS), 1, SEED)
assert len(jobs) <= 20, "dry run is limited to 20 runs"
run_all(jobs, TASKS, urls, make_box, log, Budget(CALL_CAP), time.time() + DEADLINE_S)
for u in urls: log("server_state", url=u, ps=ps(u))
print("DRY RUN COMPLETE")
