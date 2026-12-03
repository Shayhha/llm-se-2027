"""Model-based tests: the implementation against JobQueue.tla, with everystate as the oracle."""
from hypothesis import given, settings, strategies as st

from tests.driver import (JOBS, WORKERS, CheckCmd, ClaimCmd, CommitCmd, ExpireCmd,
                          conform, explain, first_refused, parse_behaviour, run, simulated_behaviours)

worker = st.sampled_from(WORKERS)
job = st.sampled_from(JOBS)
cmd = st.one_of(
    st.builds(ClaimCmd, worker, job),
    st.builds(ExpireCmd, job),
    st.builds(CheckCmd, worker),
    st.builds(CommitCmd, worker),
)


@settings(max_examples=300, deadline=None)
@given(st.lists(cmd, max_size=40))
def test_every_run_of_the_implementation_is_a_behaviour_of_the_spec(cmds):
    r = conform(run(cmds))
    assert r["status"] == "conforms", explain(r)


def test_runs_every_behaviour_generated_by_the_spec():
    files = simulated_behaviours()
    assert files
    for f in files:
        cmds = parse_behaviour(f.read_text())
        assert first_refused(cmds) == -1, f"{f.name}: the implementation refused a step the spec allows"
        r = conform(run(cmds))
        assert r["status"] == "conforms", f"{f.name}: {explain(r)}"
