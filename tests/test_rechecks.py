from scripts.rechecks import prepare, schedule


def test_recheck_preserves_identity_not_approval(tmp_path):
    row = dict(id="candidate-x", url="https://example.org/a", category="dataset",
               title="Pashto speech", source="dataverse", license="mit", review={"stage":"reviewed"})
    feed = dict(generated_on="2026-12-26", candidates=[row])
    decisions = [dict(decision="hold")]
    queue = schedule(feed, {}, decisions)
    assert queue[0]["next"] == "2027-01-02"
    assert "review" not in queue[0] and "license" not in queue[0]
    def run(day, rows, excluded=None):
        return prepare(dict(generated_on=day,candidates=rows), {"rechecks":queue},
                       {"resources":[]}, excluded or [], tmp_path/"none")
    assert not run("2026-12-27", [row])[0]["candidates"]
    assert not run("2027-01-02", [], [row])[0]["candidates"]
    due, pending = run("2027-01-02", [])
    assert due["candidates"][0]["status"] == "candidate"
    assert not schedule(due, pending, [dict(decision="publish")])


def test_limit_and_backoff(tmp_path):
    rows = [dict(id=f"candidate-{i}", url=f"https://example.org/{i}", category="paper",
                 title="Pashto speech", source="other") for i in range(22)]
    feed = dict(generated_on="2026-12-01", candidates=rows)
    queue = schedule(feed, {}, [dict(decision="retry") for _ in rows])
    due, pending = prepare(dict(generated_on="2026-12-02", candidates=[]),
                           {"rechecks":queue}, {"resources":[]}, [], tmp_path/"none")
    assert len(due["candidates"]) == 20
    updated = schedule(due, pending, [dict(decision="retry") for _ in range(20)])
    assert len(updated) == 22 and updated[0]["next"] == "2026-12-02"
    assert updated[-1]["next"] == "2026-12-04"
