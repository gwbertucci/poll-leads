"""Every number on the pages is worked out here from a published result, or has its source named here."""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tests")]
import leads  # noqa: E402
from test_published import published  # noqa: E402

PAGES = ("README.md", "docs/method.md")

# Numbers that no result here can prove, with where each comes from.
STATED = {
    "4 points with a month to go": "an example", "Python 3.12": "the version the tests run on",
    "GNU GPL, version 3": "a name", "CC BY-SA 4.0": "a name", "GPL-3.0": "a name",
    "from January 2017 to November 2026": "the scope of the archive", "since January 2024 in": "the scope of the archive",
    "148 votes in 35 countries": "the archive's list of votes in scope", "35 of the period's 148 votes": "the archive's list", "Of the other 35, 25 had": "the archive's list, by reason",
    "fewer than three pollsters and 10 had": "the archive's list, by reason", "One of the 25 is": "the archive's list",
    "24 November 2024": "Wikipedia's page of the election", "on 6 December": "the same page", "Only its reading 60 days before": "the archive",
    "Marcel Ciolacu 7 points ahead": "the archive: 24.5 and 17.6 on the average of three pollsters", "would be 9 of 13 instead of": "one more vote, whose leader did not come first",
    "90, 60, 30, 7 and 1 before": "leads.DAYS, tested below", "from 2 days after its last interview": "leads.LAG, tested below", "until 21 days after it": "leads.WINDOW, tested below",
    "with 95% ranges": "the usual range", "3 or 4 pollsters": "a way of cutting", "With 8 or more": "a way of cutting", "within 5 points of the leader": "a way of cutting",
    "Dates are written like 2026-11-29": "an example", "eprints.soton.ac.uk/421260), 2018": "the paper", "351 general elections in 45 countries": "the paper", "release of 12 August 2024": "ParlGov's readme",
}


def text(name):
    return (ROOT / name).read_text(encoding="utf-8")


def table(name):
    return pd.read_csv(ROOT / "results" / f"{name}.csv")


def percent(share):
    return f"{100 * share + 1e-9:.0f}%"


def facts():
    votes, every, counts, scores, said, formula = (table(x) for x in ("votes", "leads", "counts", "scores", "said", "formula"))
    held = leads.with_a_leader(every).assign(won=lambda x: x.came_first == "yes")
    a, b = formula.loc[formula.what == "fit", ["a", "b"]].iloc[0]
    held["chance"] = leads.chance(held.lead, held.days, a, b)
    cell = counts.set_index(["group", "days", "lead"])
    of = lambda days, size, group="all": f"{cell.loc[(group, days, size), 'came_first']} of {cell.loc[(group, days, size), 'votes']}"  # noqa: E731

    def share(days, size):
        hits, tries = cell.loc[("all", days, size), ["came_first", "votes"]].astype(int)
        return "{0} ({1:.0f} to {2:.0f})".format(percent(hits / tries), *(100 * x for x in leads.wilson(hits, tries)))

    def joined(group, days, sizes):
        rows = [cell.loc[(group, days, s)] for s in sizes if (group, days, s) in cell.index]
        return f"{sum(int(r.came_first) for r in rows)} of {sum(int(r.votes) for r in rows)}"

    small, large, names = ("under 2", "2 to 5"), ("5 to 10", "10 or more"), {"under 2": "Under 2 points", "2 to 5": "2 to 5", "5 to 10": "5 to 10", "10 or more": "10 or more", "any": "Any lead"}
    big = {days: joined("all", days, large) for days in leads.DAYS}
    worth = lambda lead, days: "{0} ({1:.0f} to {2:.0f})".format(percent(leads.worth(lead, days)[0]), *(100 * x for x in leads.worth(lead, days)[1:]))  # noqa: E731
    many = formula[formula.what == "resample"]

    def safe(days):
        """The lead at which the formula says 90%."""
        least = lambda a, b: 1.2815516 * a * days ** b  # noqa: E731
        low, high = np.percentile(least(many.a, many.b), [2.5, 97.5])
        return f"{least(a, b):.1f}", f"({low:.1f} to {high:.1f})"

    without = formula[formula.what.str.startswith("without")]
    alone = leads.chance(5, 1, without.a, without.b)
    failed = held[~held.won]
    overtaken = failed["first"] != failed.second
    worst, rest = failed.lead >= 5, failed.lead < 5
    third = held[held.leader_share - held.third_share < 5]
    few, enough = held[held.pollsters <= 4], held[held.pollsters >= 8]
    one = lambda vote, days: held[(held.vote == vote) & (held.days == days)].iloc[0]  # noqa: E731
    bulgaria, iceland, slovenia = one("BG-PARL-2021-11", 1), one("IS-PRES-2024", 1), one("SI-PARL-2022", 90)
    last = every[every.days == 1].set_index("vote").pollsters
    early = last.index.isin(every[every.days == 90].vote)
    same = [cell.loc[("the same votes at every distance", days, "any"), ["votes", "came_first"]].astype(int) for days in (1, 90)]
    kinds = votes.kind.value_counts()
    source = votes.polls_from.value_counts()
    small_print = said.set_index("chance_said")
    ways = {"How often leaders usually win": "leaders' usual rate", "How often leaders win in that band": "rate of the band", "A logistic curve for each distance": "a logistic curve for each distance",
            "A formula for each distance": "a formula for each distance", "**One formula for all**": "one formula"}
    cuts = {"Parliaments": "parliament", "Presidents": "president", "Presidents, run-offs": "president, run-off", "Before 2024": "before 2024", "Since 2024": "since 2024",
            "Polls from EOPaOD": "EOPaOD", "Polls from Wikipedia": "Wikipedia", "No members of an alliance added up": "no shares added up"}

    # What the words between the numbers claim.
    assert (bulgaria.leader, bulgaria["first"]) == ("GERB–SDS", "We Continue the Change (PP)") and (iceland.leader, iceland["first"]) == ("Katrín Jakobsdóttir", "Halla Tómasdóttir")
    assert (slovenia.leader, slovenia["first"]) == ("Slovenian Democratic Party (SDS)", "Freedom Movement")
    assert (votes.date < "2017").sum() == 1 and votes[votes.date < "2017"].iloc[0].country == "Germany" and votes.date.max() == "2026-11-29"
    assert set(every[every.leader.isna()].lead) == {0} and every.leader.isna().sum() == 2 and len(failed[worst].vote.unique()) == 9 and len(failed[worst & overtaken].vote.unique()) == 6
    assert scores.set_index("days").loc["all"].astype(float).idxmin() == "one formula"
    assert few.chance.mean() - few.won.mean() > 0.05 and third.chance.mean() - third.won.mean() > 0.05
    assert leads.DAYS == (1, 7, 30, 60, 90) and (leads.LAG, leads.WINDOW, leads.POLLSTERS) == (2, 21, 3)

    grid = [f"| {names[size]} | " + " | ".join(of(days, size) for days in leads.DAYS) + " |" for size in leads.BANDS]
    readme = [
        f"{len(votes)} national votes in {votes.country.nunique()} European countries, nearly all since 2017, and the {votes.polls.sum():,} polls before them",
        f"Of {big[1].split()[2]} leads that large, {big[1].split()[0]} held.", f"**Three months before the vote, most big leads already held:** {big[90]}.",
        "a lead of less than 2 points is a coin toss, and one of 5 points or more almost always holds",
        f"{of(1, 'under 2')} leaders came first with less than 2 points, {of(1, '2 to 5')} with 2 to 5, {of(1, '5 to 10')} with 5 to 10, and {of(1, '10 or more')} with 10 or more",
        "That was so in six of the nine votes", f"In Bulgaria in November 2021, GERB was {bulgaria.lead:.1f} points ahead the day before",
        f"where it said 70 to 80%, the leader came first {percent(small_print.loc['70 to 80', 'happened'])} of the time",
        f"only {third.won.sum()} of {len(third)} leaders came first. The formula said {percent(third.chance.mean())}",
        f"for {source['EOPaOD']} votes, Wikipedia's tables for {source['Wikipedia']}",
    ]
    method = [
        "election of 2013", f"{len(votes)} of them, in {votes.country.nunique()} countries", f"{kinds['parliament']} for a parliament, {kinds['president']} for a president and {kinds['president, run-off']} run-offs", of(60, "5 to 10"),
        "| Lead in the polls | 1 day | 7 days | 30 days | 60 days | 90 days |", *grid, *(f"| {names[size]} | " + " | ".join(share(days, size) for days in leads.DAYS) + " |" for size in (*leads.BANDS, "any")),
        f"Leads of 5 points or more held in {big[1]} votes the day before, {big[7]} a week before, {big[30]} at 30 days, {big[60]} at 60 and {big[90]} at 90",
        "| Votes | Lead under 5 points | 5 or more |", *(f"| {name} | {joined(group, 1, small)} | {joined(group, 1, large)} |" for name, group in cuts.items()),
        f"all {len(held)} readings that had a leader", f"lead / ({a:.2f} × days^{b:.3f})", "| Lead | 1 day before | 30 days | 90 days |", *(f"| {lead} points | " + " | ".join(worth(lead, days) for days in (1, 30, 90)) + " |" for lead in (2, 5, 10)),
        f"from 50% at no lead. For 5 points it is {percent(leads.worth(5, 1)[0])} the day before and {percent(leads.worth(5, 90)[0])} at 90 days",
        "worth 90% from {0} points the day before {1}, and from {2} points at 90 days {3}".format(*safe(1), *safe(90)),
        f"fitting it {len(many):,} times", f"a lead of 5 points the day before is worth between {percent(alone.min())} and {percent(alone.max())}", f"fitted on the other {votes.country.nunique() - 1}",
        "| Way | 1 day | 7 days | 30 days | 60 days | 90 days | All |", *(f"| {name} | " + " | ".join(f"{x + 1e-9:.3f}" for x in scores[way]) + " |" for name, way in ways.items()),
        *(f"| {row.chance_said}% | {row.readings} | {row.votes} | {percent(row.said)} | {percent(row.happened)} |" for row in said.itertuples()),
        f"says {percent(leads.worth(5, 1)[0])} for a lead of 5 points the day before and {percent(leads.worth(5, 90)[0])} at 90 days", f"in {percent((many.b <= 0).mean())} of the random draws",
        f"Among the {same[0].votes} votes read at all five distances, the leader came first in {same[0].came_first} the day before and in {same[1].came_first} at 90 days", "votes read at 90 days",
        f"a median of {last[early].median():.0f} pollsters in their last reading, against {last[~early].median():.0f} for the others",
        "had a lead of 5 points or more that failed", "**Bulgaria, November 2021.**", f"GERB was {bulgaria.lead:.1f} points ahead of the second", "**Iceland's president, 2024.**", f"was {iceland.lead:.1f} points ahead of the second",
        f"won, {-iceland.margin:.0f} points ahead of her", "**Slovenia, 2022.**", f"was {slovenia.lead:.1f} points ahead of the second", f"finished {-slovenia.margin:.0f} points behind",
        f"In {len(third)} readings of {third.vote.nunique()} votes", f"The leader came first in {third.won.sum()}. The formula said {percent(third.chance.mean())}",
        f"{percent(few.won.mean())} of leaders came first and the formula said {percent(few.chance.mean())}", f"{percent(enough.won.mean())} did and it said {percent(enough.chance.mean())}",
        f"{worst.sum()} readings of {failed[worst].vote.nunique()} votes had a lead of 5 points or more that failed. In {(worst & overtaken).sum()} of the {worst.sum()}, the winner was not the second in the polls. For smaller leads that failed, it was so in {(rest & overtaken).sum()} of {rest.sum()}.",
        f"Polls of {source['EOPaOD']} votes", f"Polls of {source['Wikipedia']} votes",
    ]
    return {"README.md": readme, "docs/method.md": method}


def words_of(name):
    """What a reader sees: no code, no tags, no addresses. The words that stand in for a picture stay."""
    page = re.sub(r"```.*?```", " ", text(name), flags=re.S)
    page = re.sub(r"\[!\[.*?\)\]\(.*?\)", " ", page)
    page = re.sub(r'<img [^>]*alt="([^"]*)"[^>]*>', r"\1", page)
    return re.sub(r"<[^>]*>|`[^`]*`", " ", page)


@pytest.mark.parametrize("name", PAGES)
def test_every_number_has_a_source(name):
    page, known = words_of(name), facts()[name]
    assert [x for x in known if x not in page] == []
    for passage in sorted([*known, *STATED], key=len, reverse=True):
        page = page.replace(passage, " ")
    page = re.sub(r"\]\((?:[^()]|\([^)]*\))*\)", "]", page)  # addresses, which may hold brackets
    assert [line.strip() for line in page.splitlines() if re.search(r"\d", line)] == []


def test_every_stated_number_is_on_a_page():
    pages = " ".join(words_of(name) for name in PAGES)
    assert [x for x in STATED if x not in pages] == []


def test_the_examples_say_what_the_command_says(capsys):
    shown = re.search(r"\$ python leads\.py worth (\S+) --days (\d+)\n(.*?)```", text("README.md"), re.S)
    leads.main(["worth", shown[1], "--days", shown[2]])
    assert capsys.readouterr().out == shown[3]
    a, b = table("formula").loc[0, ["a", "b"]]
    assert f"`=NORM.S.DIST(lead/({a:.2f}*days^{b:.3f}),TRUE)`" in text("docs/method.md")


@pytest.mark.parametrize("name", PAGES)
def test_every_link_inside_the_repository_leads_somewhere(name):
    page, files = text(name), {x.relative_to(ROOT).as_posix() for x in published()}
    folders = {parent.as_posix() for x in files for parent in Path(x).parents}
    links = re.findall(r"\]\((?!http)([^)]+)\)", page) + re.findall(r'(?:src|srcset)="([^"]+)"', page)
    assert links
    for link in links:
        where, _, part = link.partition("#")
        target = (ROOT / Path(name).parent / where).resolve().relative_to(ROOT.resolve()).as_posix() if where else name
        assert target in files | folders, link
        if part:
            headings = [re.sub(r"[^\w\- ]", "", x.lower()).replace(" ", "-") for x in re.findall(r"^#+ (.+)$", text(target), re.M)]
            assert part in headings, link


def test_no_word_on_a_vote_to_come():
    # The pages describe votes that are over. The years after the last of them have no place here.
    for name in PAGES:
        assert not re.search(r"\b20(2[7-9]|[3-9]\d)\b", text(name))
