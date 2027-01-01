"""What is published follows from results/leads.csv, names its sources, and holds no poll."""
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import leads  # noqa: E402

COLUMNS = {
    "votes": ["vote", "country", "date", "kind", "first", "first_share", "runner_up", "runner_up_share", "polls", "polls_from", "polls_in_seats", "polls_source", "result_source"],
    "leads": ["vote", "country", "date", "kind", "polls_from", "days", "pollsters", "leader", "leader_share", "second", "second_share", "third", "third_share", "lead", "first", "margin", "came_first", "added_up"],
    "counts": ["group", "days", "lead", "votes", "came_first", "share", "low", "high"], "formula": ["what", "a", "b"],
    "scores": ["days", "leaders' usual rate", "rate of the band", "a logistic curve for each distance", "a formula for each distance", "one formula"], "said": ["chance_said", "readings", "votes", "said", "happened"],
}


def published():
    """Every file of the repository that .gitignore lets through. Its patterns are kept simple enough to read here."""
    lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    patterns = [x.strip().rstrip("/") for x in lines if x.strip() and not x.startswith("#")]
    paths = {x[1:] for x in patterns if x.startswith("/")}
    names = {x for x in patterns if not x.startswith("/")} | {".git"}

    def let_through(path):
        parts = path.relative_to(ROOT).parts
        return not names & set(parts) and not any("/".join(parts[: i + 1]) in paths for i in range(len(parts)))

    return sorted(x for x in ROOT.rglob("*") if x.is_file() and let_through(x))


def table(name):
    return pd.read_csv(ROOT / "results" / f"{name}.csv")


def text(path):
    return "" if path.suffix == ".png" else path.read_text(encoding="utf-8")


def test_the_results_are_the_ones_the_code_makes():
    made = leads.summaries(leads.with_a_leader(table("leads")))
    assert {x.stem for x in (ROOT / "results").glob("*.csv")} == {"votes", "leads", *made}
    for name, fresh in made.items():
        held = table(name)
        assert held.columns.tolist() == fresh.columns.tolist() and len(held) == len(fresh)
        for column in held:
            if pd.api.types.is_numeric_dtype(held[column]):
                assert np.allclose(held[column], fresh[column].astype(float), atol=0.002, rtol=0.002), (name, column)
            else:
                assert held[column].astype(str).tolist() == fresh[column].astype(str).tolist(), (name, column)


def test_the_tables_agree_with_themselves_and_with_one_another():
    votes, every = table("votes"), table("leads")
    assert votes.vote.is_unique and not every.duplicated(["vote", "days"]).any() and set(every.vote) == set(votes.vote)
    assert (every.pollsters >= leads.POLLSTERS).all() and set(every.days) == set(leads.DAYS)
    assert ((every.leader_share - every.second_share - every.lead).abs() < 0.0111).all() and (every.lead >= 0).all()
    assert (every.third_share.dropna() <= every.second_share[every.third_share.notna()]).all()
    held = leads.with_a_leader(every)
    assert ((held.margin > 0) == (held.came_first == "yes")).all() and ((held.leader == held["first"]) == (held.came_first == "yes")).all()
    joined = every.merge(votes, on="vote", suffixes=("", "_of_the_vote"))
    for column in ("country", "date", "kind", "first", "polls_from"):
        assert (joined[column] == joined[f"{column}_of_the_vote"]).all()
    assert (votes.first_share > votes.runner_up_share).all()


def test_every_vote_names_the_exact_version_of_its_sources():
    for vote in table("votes").itertuples():
        pattern = r"https://github\.com/filipvanlaenen/eopaod/blob/[0-9a-f]{40}/docs/[\w-]+\.csv" if vote.polls_from == "EOPaOD" else r"https://en\.wikipedia\.org/w/index\.php\?title=\S+&oldid=\d+"
        assert all(re.fullmatch(pattern, x) for x in vote.polls_source.split()), vote.vote
        assert re.fullmatch(r"ParlGov, election \d+", vote.result_source) or all(re.match(r"https?://", x) for x in vote.result_source.split()), vote.vote


def test_no_poll_is_published():
    # Averages, never a pollster's own figures: the tables have these columns and no others.
    assert {x: table(x).columns.tolist() for x in COLUMNS} == COLUMNS
    assert not any("archive" in x.relative_to(ROOT).parts for x in published())
    assert [x.name for x in published() if x.stat().st_size > 1_000_000] == []


def test_no_private_word():
    # The names to look for are not written here: PRIVATE_WORDS points to a file outside the repository, one to a line.
    words = Path(os.environ["PRIVATE_WORDS"]).read_text(encoding="utf-8").splitlines() if os.environ.get("PRIVATE_WORDS") else []
    for x in published():
        held = text(x).lower().replace("github.com/gwbertucci/", "")
        assert [w for w in words if w.strip() and w.lower() in held] == [], x
        assert not re.search("/users" + "/|/home" + "/", re.sub(r"https?://\S+", " ", held)), x


@pytest.mark.parametrize("name, first", [("LICENSE", "MIT License"), ("results/LICENSE", "GNU GENERAL PUBLIC LICENSE")])
def test_the_licences_are_there(name, first):
    assert text(ROOT / name).strip().startswith(first)
