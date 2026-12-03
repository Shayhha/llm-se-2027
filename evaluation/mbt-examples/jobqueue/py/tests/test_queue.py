"""Example-based unit tests: the cases someone thought of."""
from jobqueue.queue import claim, commit, expire, is_valid_lease, make_empty_queue
from jobqueue.result import Failure, Ok, bind


def test_commits_a_claimed_job():
    r = bind(claim(make_empty_queue(["j1"]), "w1", "j1"), lambda c: commit(c.queue, c.lease))
    assert isinstance(r, Ok) and r.value.jobs["j1"].status == "done"


def test_refuses_to_claim_a_leased_job():
    r = bind(claim(make_empty_queue(["j1"]), "w1", "j1"), lambda c: claim(c.queue, "w2", "j1"))
    assert isinstance(r, Failure)


def test_rejects_a_commit_with_a_stale_lease():
    match claim(make_empty_queue(["j1"]), "w1", "j1"):
        case Ok(c1):
            match bind(expire(c1.queue, "j1"), lambda q: claim(q, "w2", "j1")):
                case Ok(c2):
                    assert not is_valid_lease(c2.queue, c1.lease)
                    assert isinstance(commit(c2.queue, c1.lease), Failure)
                    assert isinstance(commit(c2.queue, c2.lease), Ok)
                    return
    raise AssertionError("setup failed")
