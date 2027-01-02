            {"job_id": "root"},
            {"job_id": "child", "depends_on": ["root"]},
            {"job_id": "grandchild", "depends_on": ["child"]},
        ],
    )
    claimed = await store.claim_next(worker_id="worker")
    assert claimed is not None and claimed.id == "root"
    root = next(row for row in jobs.rows.values() if row["job_id"] == "root")
    root["attempt"] = root["max_attempts"]
    root["lease_expires_at"] = jobs.server_now - timedelta(seconds=1)

    assert await store.claim_next(worker_id="replacement-worker") is None

    assert (await store.get(organization_id="org", project_id="project", job_id="root")).status == "failed"
    assert (await store.get(organization_id="org", project_id="project", job_id="child")).status == "cancelled"
    assert (await store.get(organization_id="org", project_id="project", job_id="grandchild")).status == "cancelled"
    terminal_events = [
        event for event in events.events
        if event.get("job_id") in {"root", "child", "grandchild"}
    ]
    assert {event["event"] for event in terminal_events if event["job_id"] == "root"} == {"job.queued", "job.leased", "job.failed"}
    assert {
        (event["job_id"], event["event"], event.get("reason"))
        for event in terminal_events if event["job_id"] in {"child", "grandchild"}
    } == {
        ("child", "job.cancelled", "dependency_terminal"),
        ("grandchild", "job.cancelled", "dependency_terminal"),
    }


@pytest.mark.asyncio