"""What is a poll lead worth? How often the leader in the polls came first, by the size of the lead and the days left.

python leads.py worth LEAD --days N    what a lead of LEAD points is worth, N days before the vote (1 to 90)
python leads.py count                  results/leads.csv -> the counts, the formula and its scores
python leads.py read FOLDER            polls and official results -> results/votes.csv and results/leads.csv
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import norm

RESULTS = Path(__file__).resolve().parent / "results"
DAYS = (1, 7, 30, 60, 90)  # days before the vote at which the polls are read
LAG, WINDOW = 2, 21  # a poll counts from 2 days after its last interview until 21 days after it
POLLSTERS = 3  # a reading needs this many, and so does a party in it
BANDS = {"under 2": (0, 2), "2 to 5": (2, 5), "5 to 10": (5, 10), "10 or more": (10, np.inf)}
RESAMPLES, SEED = 1000, 0


# ---- From polls to leads

def average(polls, day):
    """What the polls said on `day`: (the average share by party, highest first; pollsters; parties with a share added
    up from several figures), or None with too few pollsters. Only polls known by that day are looked at."""
    seen = polls[(polls.end <= day - pd.Timedelta(days=LAG)) & (polls.end >= day - pd.Timedelta(days=WINDOW))]
    # Of a pollster's polls the latest counts. On the same day: the larger sample, then the one with fewer
    # undecided taken out, then the later in the list.
    order = seen.drop_duplicates("poll").assign(size=lambda x: x["sample"].fillna(-1), kept=lambda x: -x.left_out).sort_values(["end", "size", "kept", "poll"])
    seen = seen[seen.poll.isin(order.groupby("pollster").poll.last())]
    table = seen.pivot(index="pollster", columns="party", values="share")
    if len(table) < POLLSTERS:
        return None
    listed = table.notna().sum()
    shares = table.mean()[(listed >= POLLSTERS) & (listed >= len(table) / 2)]
    return shares.sort_values(ascending=False, kind="stable"), len(table), set(seen[seen.figures > 1].party)


def read(folder):
    """The two published tables, one row a vote and one row a reading, from the four tables of a folder."""
    votes = pd.read_csv(folder / "votes.csv").sort_values(["date", "vote"])
    polls = pd.read_csv(folder / "polls.csv", parse_dates=["end"])
    results = pd.read_csv(folder / "results.csv")
    names = pd.read_csv(folder / "parties.csv").set_index("party").name
    shown, rows = [], []
    for vote in votes.itertuples():
        held = polls[polls.vote == vote.vote]
        result = results[results.vote == vote.vote].set_index("party").share.sort_values(ascending=False)
        first, runner_up = result.index[:2]
        shown.append({"vote": vote.vote, "country": vote.country, "date": vote.date, "kind": vote.kind, "first": names[first], "first_share": round(result[first], 2),
                      "runner_up": names[runner_up], "runner_up_share": round(result[runner_up], 2), "polls": held.poll.nunique(), "polls_from": vote.polls_from, "polls_in_seats": vote.polls_in_seats,
                      "polls_source": vote.polls_source, "result_source": vote.result_source})
        for days in DAYS:
            found = average(held, pd.Timestamp(vote.date) - pd.Timedelta(days=days))
            if found is None:
                continue
            shares, pollsters, added_up = found
            leader, second = shares.index[:2]
            lead = round(shares[leader] - shares[second], 3)
            row = {"vote": vote.vote, "country": vote.country, "date": vote.date, "kind": vote.kind, "polls_from": vote.polls_from, "days": days, "pollsters": pollsters,
                   "leader": names[leader], "leader_share": round(shares[leader], 2), "second": names[second], "second_share": round(shares[second], 2),
                   "third": np.nan, "third_share": np.nan, "lead": lead, "first": names[first], "margin": np.nan, "came_first": "yes" if leader == first else "no", "added_up": "yes" if {leader, second} & added_up else "no"}
            if len(shares) > 2:
                row.update(third=names[shares.index[2]], third_share=round(shares.iloc[2], 2))
            if leader in result.index:
                row["margin"] = round(result[leader] - result.drop(leader).iloc[0], 2)  # the leader's own, below zero when somebody else came first
            if lead == 0:
                row.update(leader=np.nan, second=np.nan, third=np.nan, margin=np.nan, came_first=np.nan)
            rows.append(row)
    return pd.DataFrame(shown), pd.DataFrame(rows)


# ---- From leads to counts

def with_a_leader(table):
    return table[table.leader.notna()]


def band(lead):
    return next(name for name, (low, high) in BANDS.items() if low <= lead < high)


def wilson(hits, tries, z=1.96):
    """The 95% range of a share, by Wilson's formula. It takes the votes as independent of one another."""
    share, spread = hits / tries, z * z / tries
    middle, half = share + spread / 2, z * np.sqrt(share * (1 - share) / tries + spread / (4 * tries))
    return (middle - half) / (1 + spread), (middle + half) / (1 + spread)


def groups(table):
    """The votes looked at whole, and then cut in ways that could have changed the answer."""
    full = table.groupby("vote").days.transform("nunique") == len(DAYS)
    yield "all", table
    yield "the same votes at every distance", table[full]
    for kind, rows in table.groupby("kind"):
        yield kind, rows
    yield "before 2024", table[table.date < "2024"]
    yield "since 2024", table[table.date >= "2024"]
    for source, rows in table.groupby("polls_from"):
        yield source, rows
    yield "no shares added up", table[table.added_up == "no"]


def count(table):
    out = []
    for name, rows in groups(table):
        rows = rows.assign(band=rows.lead.map(band))
        for days in DAYS:
            for size in ("any", *BANDS):
                here = rows[(rows.days == days) & ((rows.band == size) | (size == "any"))]
                if len(here):
                    hits = int((here.came_first == "yes").sum())
                    low, high = wilson(hits, len(here))
                    out.append({"group": name, "days": days, "lead": size, "votes": len(here), "came_first": hits, "share": round(hits / len(here), 3), "low": round(low, 3), "high": round(high, 3)})
    return pd.DataFrame(out)


# ---- One formula for any lead and any day

def chance(lead, days, a, b):
    """The chance that the leader comes first. The final gap is taken as the lead plus an error with a normal spread,
    and the spread as a x days^b."""
    return norm.cdf(lead / (a * np.asarray(days, dtype=float) ** b))


def fit(table):
    """The a and b under which what happened was likeliest."""
    lead, days, won = table.lead.to_numpy(), table.days.to_numpy(dtype=float), (table.came_first == "yes").to_numpy()

    def surprise(q):
        said = chance(lead, days, np.exp(q[0]), q[1]).clip(1e-9, 1 - 1e-9)
        return -np.log(np.where(won, said, 1 - said)).sum()

    q = minimize(surprise, (1.5, 0.1), method="Nelder-Mead", options={"xatol": 1e-6, "fatol": 1e-8}).x
    return float(np.exp(q[0])), float(q[1])


def resample(table, times, seed):
    """Fits on countries drawn again and again with replacement: the votes of a country stand or fall together."""
    rng, by_country = np.random.default_rng(seed), [rows for _, rows in table.groupby("country")]
    return np.array([fit(pd.concat([by_country[i] for i in rng.integers(len(by_country), size=len(by_country))])) for _ in range(times)])


def said_from_outside(table):
    """What each way would have said of every reading, learned only from the votes of other countries."""
    out = []
    for country, own in table.groupby("country"):
        rest = table[table.country != country]
        won, a_b = rest.came_first == "yes", fit(rest)
        flat = won.groupby(rest.days).mean()
        cells = won.groupby([rest.days, rest.lead.map(band)]).agg(["sum", "size"])
        by_band = (cells["sum"] + 0.5) / (cells["size"] + 1)
        by_day = {days: fit_one(rest[rest.days == days]) for days in own.days.unique()}
        curves = {days: logistic(rest[rest.days == days]) for days in own.days.unique()}
        out.append(pd.DataFrame({"leaders' usual rate": own.days.map(flat).astype(float), "rate of the band": [by_band.get((d, band(x)), 0.5) for d, x in zip(own.days, own.lead)],
                                 "a logistic curve for each distance": [expit(curves[d][0] + curves[d][1] * x) for d, x in zip(own.days, own.lead)],
                                 "a formula for each distance": [norm.cdf(x / by_day[d]) for d, x in zip(own.days, own.lead)], "one formula": chance(own.lead, own.days, *a_b)}, index=own.index))
    return pd.concat(out).loc[table.index]


def fit_one(rows):
    """The spread of one distance on its own."""
    lead, won = rows.lead.to_numpy(), (rows.came_first == "yes").to_numpy()
    grid = np.geomspace(0.5, 60, 800)
    said = norm.cdf(lead[:, None] / grid).clip(1e-9, 1 - 1e-9)
    return grid[np.log(np.where(won[:, None], said, 1 - said)).sum(axis=0).argmax()]


def summaries(table):
    """The published tables that follow from results/leads.csv."""
    a, b = fit(table)
    many = resample(table, RESAMPLES, SEED)
    without = {country: fit(table[table.country != country]) for country in sorted(table.country.unique())}
    formula = pd.DataFrame([("fit", a, b), *((f"without {country}", *q) for country, q in without.items()), *(("resample", *q) for q in many)], columns=["what", "a", "b"]).round(6)

    said, won = said_from_outside(table), (table.came_first == "yes").astype(float)
    miss = said.sub(won, axis=0) ** 2
    scores = pd.concat([miss.groupby(table.days).mean(), miss.mean().to_frame("all").T]).round(6).rename_axis("days").reset_index()
    ours = said["one formula"]
    steps = pd.cut(ours, (0.5, 0.6, 0.7, 0.8, 0.9, 0.95, 1.0), include_lowest=True, labels=["50 to 60", "60 to 70", "70 to 80", "80 to 90", "90 to 95", "95 to 100"])
    kept = pd.DataFrame({"said": ours, "happened": won, "readings": 1, "vote": table.vote}).groupby(steps, observed=True)
    kept = kept.agg(readings=("readings", "size"), votes=("vote", "nunique"), said=("said", "mean"), happened=("happened", "mean")).round(6).rename_axis("chance_said").reset_index()
    return {"counts": count(table), "formula": formula, "scores": scores, "said": kept}


def worth(lead, days, folder=RESULTS):
    """The chance that a lead comes first and its 95% range, from the published formula."""
    table = pd.read_csv(folder / "formula.csv")
    a, b = table.loc[table.what == "fit", ["a", "b"]].iloc[0]
    many = table[table.what == "resample"]
    low, high = np.percentile(chance(lead, days, many.a.to_numpy(), many.b.to_numpy()), [2.5, 97.5])
    return float(chance(lead, days, a, b)), float(low), float(high)


def answer(lead, days):
    said, low, high = worth(lead, days)
    counts = pd.read_csv(RESULTS / "counts.csv")
    near = min(DAYS, key=lambda d: abs(d - days))
    row = counts[(counts.group == "all") & (counts.days == near) & (counts.lead == band(lead))].iloc[0]
    before = lambda n: f"{n} day{'s' * (n != 1)} before the vote"  # noqa: E731
    in_100 = lambda share: "over 99" if share > 0.99 else f"{100 * share:.0f}"  # noqa: E731
    about = "" if said > 0.99 else "about "
    return (f"A lead of {lead:g} point{'s' * (lead != 1)}, {before(days)}: the leader comes first {about}{in_100(said)} times in 100.\n"
            f"95% range: {in_100(low)} to {in_100(high)}.\n"
            f"Counted {before(near)}: {row.came_first} of {row.votes} leaders ahead by {row.lead} points came first.")


def logistic(rows):
    """A curve with a level of its own, so that no lead need not mean an even chance."""
    lead, side = rows.lead.to_numpy(), np.where(rows.came_first == "yes", 1, -1)
    return minimize(lambda q: np.logaddexp(0, -side * (q[0] + q[1] * lead)).sum(), (0, 0.3)).x


def main(words=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parts = parser.add_subparsers(dest="part", required=True, metavar="worth, count or read")
    ask = parts.add_parser("worth", help="what a lead is worth")
    ask.add_argument("lead", type=float, help="the lead over the second, in points")
    ask.add_argument("--days", type=int, required=True, help="days before the vote, 1 to 90")
    parts.add_parser("count", help="results/leads.csv -> the counts, the formula and its scores")
    parts.add_parser("read", help="polls and results -> results/leads.csv").add_argument("folder", type=Path)
    given = parser.parse_args(words)
    if given.part == "worth":
        if not 0 < given.lead <= 100:
            parser.error("the lead must be above 0 and at most 100 points: a tie has no leader")
        if not DAYS[0] <= given.days <= DAYS[-1]:
            parser.error(f"the polls were read {DAYS[0]} to {DAYS[-1]} days before the vote, so ask for a day in between")
        print(answer(given.lead, given.days))
        return
    made = dict(zip(("votes", "leads"), read(given.folder))) if given.part == "read" else summaries(with_a_leader(pd.read_csv(RESULTS / "leads.csv")))
    for name, table in made.items():
        table.to_csv(RESULTS / f"{name}.csv", index=False, lineterminator="\n")
        print(f"results/{name}.csv: {len(table)} rows")


if __name__ == "__main__":
    main()
