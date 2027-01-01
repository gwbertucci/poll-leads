"""The counting is right on made-up polls whose answers are known by hand, and no reading looks ahead."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import leads  # noqa: E402

VOTE = pd.Timestamp("2030-06-30")


def polls(*rows):
    """(pollster, days before the vote that the poll ended, {party: share}) and, when it matters, sample and left_out."""
    out = []
    for number, (pollster, before, shares, *more) in enumerate(rows, 1):
        sample, left_out = (*more, np.nan, 0.0)[:2] if len(more) < 2 else more
        out += [{"vote": "V", "poll": number, "pollster": pollster, "end": VOTE - pd.Timedelta(days=before), "sample": sample, "left_out": left_out,
                 "party": party, "share": share, "figures": 1} for party, share in shares.items()]
    return pd.DataFrame(out)


def shares(held, days):
    found = leads.average(held, VOTE - pd.Timedelta(days=days))
    return None if found is None else found[0].to_dict()


THREE = (("P", 10, {"A": 40, "B": 30}), ("Q", 11, {"A": 37, "B": 33}), ("R", 12, {"A": 34, "B": 36}))


def test_plain_average_of_the_latest_poll_of_each_pollster():
    held = polls(("P", 14, {"A": 10, "B": 60}), *THREE)
    assert shares(held, 1) == {"A": 37.0, "B": 33.0}
    assert leads.average(held, VOTE - pd.Timedelta(days=1))[1] == 3


def test_fewer_than_three_pollsters_give_no_reading():
    assert shares(polls(*THREE[:2], ("P", 9, {"A": 50, "B": 20})), 1) is None


@pytest.mark.parametrize("before, counted", [(2, False), (3, True), (22, True), (23, False)])
def test_edges_of_the_three_weeks(before, counted):
    # One day before the vote: a poll must have ended at least 2 days and at most 21 days earlier.
    held = polls(*THREE[:2], ("R", before, {"A": 34, "B": 36}))
    assert (shares(held, 1) is not None) == counted


def test_no_reading_looks_ahead():
    early = polls(("P", 70, {"A": 30, "B": 25, "C": 45}), ("Q", 68, {"A": 32, "B": 27, "C": 41}), ("R", 66, {"A": 31, "B": 26, "C": 43}))
    later = polls(*(("PQR"[i % 3], before, {"A": 60, "B": 38, "D": 2}) for i, before in enumerate(range(60, 2, -5))))
    both = pd.concat([early, later.assign(poll=later.poll + 100)])
    # C led two months before and then withdrew: it still led then.
    assert shares(both, 60) == shares(early, 60) == {"C": 43.0, "A": 31.0, "B": 26.0}


def test_a_party_counts_when_three_pollsters_and_half_of_them_list_it():
    held = polls(*((name, 5, {"A": 40, "B": 30, **({"C": 90} if i < 3 else {}), **({"D": 95} if i < 2 else {})}) for i, name in enumerate("PQRSTU")))
    assert shares(held, 1) == {"C": 90.0, "A": 40.0, "B": 30.0}
    more = pd.concat([held, polls(("V", 5, {"A": 40, "B": 30})).assign(poll=99)])
    assert shares(more, 1) == {"A": 40.0, "B": 30.0}


def test_two_polls_that_ended_on_the_same_day():
    start = THREE[1:]
    big = polls(*start, ("P", 5, {"A": 50, "B": 20}, 2000), ("P", 5, {"A": 20, "B": 50}, 1000))
    fewer_left_out = polls(*start, ("P", 5, {"A": 50, "B": 20}, 1000, 3), ("P", 5, {"A": 20, "B": 50}, 1000, 9))
    later_in_file = polls(*start, ("P", 5, {"A": 20, "B": 50}, 1000), ("P", 5, {"A": 50, "B": 20}, 1000))
    for held in (big, fewer_left_out, later_in_file):
        assert shares(held, 1) == {"A": pytest.approx((50 + 37 + 34) / 3), "B": pytest.approx((20 + 33 + 36) / 3)}


def folder(tmp_path, held, result):
    held.assign(end=held.end.dt.strftime("%Y-%m-%d")).to_csv(tmp_path / "polls.csv", index=False)
    pd.DataFrame([{"vote": "V", "country": "Nowhere", "date": "2030-06-30", "kind": "parliament", "polls_from": "a list", "polls_in_seats": "no", "polls_source": "x", "result_source": "y"}]).to_csv(tmp_path / "votes.csv", index=False)
    pd.DataFrame([{"vote": "V", "party": p, "share": s} for p, s in result.items()]).to_csv(tmp_path / "results.csv", index=False)
    names = sorted(set(held.party) | set(result))
    pd.DataFrame({"party": names, "name": [f"Party {x}" for x in names]}).to_csv(tmp_path / "parties.csv", index=False)
    return leads.read(tmp_path)


def test_a_reading_from_the_files(tmp_path):
    votes, table = folder(tmp_path, polls(*THREE), {"A": 33.0, "B": 35.5, "C": 20})
    assert table.days.tolist() == [1, 7]  # the polls ended 10 to 12 days before the vote
    row = table.iloc[0]
    assert (row.leader, row.second, row["first"]) == ("Party A", "Party B", "Party B")
    assert (row.lead, row.margin, row.came_first, row.pollsters) == (4.0, -2.5, "no", 3)
    assert (votes.iloc[0]["first"], votes.iloc[0].first_share, votes.iloc[0].runner_up) == ("Party B", 35.5, "Party A")
    assert pd.isna(row.third) and votes.iloc[0].polls == 3


def test_the_third_of_the_polls_is_kept(tmp_path):
    held = polls(*((name, 5, {"A": 40, "B": 30, "C": 20 + i, "D": 1}) for i, name in enumerate("PQR")))
    row = folder(tmp_path, held, {"A": 50, "B": 40})[1].iloc[0]
    assert (row.third, row.third_share) == ("Party C", 21.0)


def test_a_leader_who_was_not_on_the_ballot_did_not_come_first(tmp_path):
    table = folder(tmp_path, polls(*THREE), {"B": 60, "C": 40})[1]
    assert table.came_first.tolist() == ["no", "no"] and table.margin.isna().all()


def test_a_tie_in_the_polls_has_no_leader(tmp_path):
    tied = polls(("P", 10, {"A": 40, "B": 30}), ("Q", 11, {"A": 33, "B": 33}), ("R", 12, {"A": 30, "B": 40}))
    table = folder(tmp_path, tied, {"A": 50, "B": 40})[1]
    assert table.leader.isna().all() and table.came_first.isna().all() and table.lead.tolist() == [0.0, 0.0]
    assert leads.with_a_leader(table).empty


def test_a_figure_added_up_from_several_is_marked(tmp_path):
    held = polls(*THREE)
    held.loc[(held.party == "B") & (held.pollster == "Q"), "figures"] = 2
    assert folder(tmp_path, held, {"A": 50, "B": 40})[1].added_up.tolist() == ["yes", "yes"]
    assert folder(tmp_path, polls(*THREE), {"A": 50, "B": 40})[1].added_up.tolist() == ["no", "no"]


def test_a_lead_on_an_edge_goes_up():
    assert [leads.band(x) for x in (0.01, 1.99, 2.0, 4.99, 5.0, 9.99, 10.0, 60)] == ["under 2", "under 2", "2 to 5", "2 to 5", "5 to 10", "5 to 10", "10 or more", "10 or more"]


def test_the_range_of_a_share():
    # Wilson's interval, from the textbook formula worked by hand for 5 of 10 and 10 of 10.
    assert leads.wilson(5, 10) == pytest.approx((0.2366, 0.7634), abs=1e-4)
    assert leads.wilson(10, 10) == pytest.approx((0.7225, 1.0), abs=1e-4)


def made_up(a, b, votes=3000, seed=0):
    """Votes whose chance is known: the leader comes first when lead + noise of size a x days^b stays above zero."""
    rng = np.random.default_rng(seed)
    rows = []
    for i in range(votes):
        days = int(rng.choice(leads.DAYS))
        lead = float(rng.uniform(0.1, 20))
        won = lead + rng.normal(0, a * days ** b) > 0
        rows.append({"vote": f"V{i}", "country": f"C{i % 30}", "date": "2030-01-01", "kind": "parliament", "polls_from": "a list", "days": days, "lead": lead,
                     "leader": "A", "added_up": "no", "came_first": "yes" if won else "no"})
    return pd.DataFrame(rows)


@pytest.mark.parametrize("a, b", [(5.0, 0.2), (8.0, 0.0)])
def test_the_formula_finds_what_was_planted(a, b):
    table = made_up(a, b)
    found = leads.fit(table)
    assert found[0] == pytest.approx(a, rel=0.15) and found[1] == pytest.approx(b, abs=0.05)
    many = leads.resample(table, 200, seed=1)
    for lead, days in ((3, 1), (3, 90), (8, 30)):
        low, high = np.percentile(leads.chance(lead, days, many[:, 0], many[:, 1]), [2.5, 97.5])
        assert low < leads.chance(lead, days, a, b) < high


def test_a_country_is_scored_without_its_own_votes():
    table = made_up(5, 0.1, votes=300)
    said = leads.said_from_outside(table)
    own = table.country == "C3"
    flipped = table.assign(came_first=np.where(own, np.where(table.came_first == "yes", "no", "yes"), table.came_first))
    again = leads.said_from_outside(flipped)
    assert again.loc[own].equals(said.loc[own])
    assert not again.loc[~own].equals(said.loc[~own])


def test_the_chance_behaves():
    assert leads.chance(0, 30, 5, 0.1) == 0.5
    assert leads.chance(4, 30, 5, 0.1) < leads.chance(5, 30, 5, 0.1) < 1
    assert leads.chance(4, 1, 5, 0.1) > leads.chance(4, 90, 5, 0.1) > 0.5


@pytest.mark.parametrize("words", [["-1", "--days", "30"], ["4", "--days", "0"], ["4", "--days", "91"], ["4"], ["four", "--days", "30"]])
def test_worth_refuses_what_was_never_counted(words, capsys):
    with pytest.raises(SystemExit) as stop:
        leads.main(["worth", *words])
    assert stop.value.code != 0


def test_worth_answers_from_the_published_formula(capsys):
    leads.main(["worth", "4", "--days", "30"])
    said, low, high = leads.worth(4, 30)
    first, spread, counted = capsys.readouterr().out.splitlines()
    assert first == f"A lead of 4 points, 30 days before the vote: the leader comes first about {100 * said:.0f} times in 100."
    assert spread == f"95% range: {100 * low:.0f} to {100 * high:.0f}."
    assert counted == "Counted 30 days before the vote: 9 of 16 leaders ahead by 2 to 5 points came first."


def test_worth_never_says_certain(capsys):
    leads.main(["worth", "40", "--days", "1"])
    assert "comes first over 99 times in 100.\n95% range: over 99 to over 99." in capsys.readouterr().out


def test_worth_between_two_readings_shows_the_nearest_count(capsys):
    leads.main(["worth", "1", "--days", "70"])
    assert "A lead of 1 point, 70 days before" in (out := capsys.readouterr().out) and "Counted 60 days before" in out
