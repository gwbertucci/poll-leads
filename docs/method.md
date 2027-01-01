# How it was counted and checked

The question: when somebody leads the polls by so many points, so many days before the vote, how often do they come first? This is a description of votes that are over, not a test of a prediction.

## The votes

In scope are all national parliamentary elections and all rounds of direct presidential elections:

- from January 2017 to November 2026 in the European Union, the United Kingdom, Norway, Switzerland and Iceland
- since January 2024 in Bosnia and Herzegovina, Georgia, Moldova and Serbia
- Germany's election of 2013, because the source holds its polls

That is 148 votes in 35 countries. 113 of them, in 28 countries, had enough polls on the last day before the vote and are counted: 78 for a parliament, 24 for a president and 11 run-offs. Of the other 35, 25 had fewer than three pollsters and 10 had no page of national polls that could be read. No vote of Belgium, Bosnia and Herzegovina, Latvia, Lithuania, Luxembourg, Serbia or Switzerland is counted.

One of the 25 is Romania's first round of 24 November 2024, which the Constitutional Court [annulled](https://en.wikipedia.org/wiki/2024_Romanian_presidential_election) on 6 December. Only its reading 60 days before had three pollsters. They had Marcel Ciolacu 7 points ahead, and he came third. With it, the count for that cell would be 9 of 13 instead of 9 of 12.

## Reading the polls

Each vote is read on five days: 90, 60, 30, 7 and 1 before it.

- **Only what was known that day.** A poll counts from 2 days after its last interview, the time it takes to be published, until 21 days after it.
- **One poll a pollster,** the latest.
- **At least three pollsters.** With fewer there is no reading.
- **A plain average,** with no weights. A party counts when at least three pollsters, and at least half of those in the same reading, list it.
- **The lead** is the leader's average less the second's. Two readings were exact ties, had no leader and are left out.

Undecided voters are taken out where a pollster had left them in. Dutch polls come in seats and were turned into shares of the chamber. Polls of Great Britain leave out Northern Ireland, so its results do too. France's parliament is read on its first round. Alliances are counted as they stood on the ballot: in polls taken before one formed, its members' shares are added up.

The leader came first when no other party, alliance or candidate got more votes in the official count. That does not say who governed afterwards.

## The counts

How many leaders came first, by the size of the lead and the days left:

| Lead in the polls | 1 day | 7 days | 30 days | 60 days | 90 days |
|---|---|---|---|---|---|
| Under 2 points | 10 of 22 | 8 of 17 | 7 of 11 | 3 of 7 | 1 of 4 |
| 2 to 5 | 15 of 19 | 14 of 20 | 9 of 16 | 11 of 12 | 9 of 10 |
| 5 to 10 | 32 of 34 | 27 of 30 | 13 of 16 | 9 of 12 | 10 of 12 |
| 10 or more | 38 of 38 | 34 of 34 | 20 of 20 | 12 of 12 | 14 of 15 |

Fewer votes have enough polls early on, so the columns on the right rest on little. The same as shares, with 95% ranges:

| Lead in the polls | 1 day | 7 days | 30 days | 60 days | 90 days |
|---|---|---|---|---|---|
| Under 2 points | 45% (27 to 65) | 47% (26 to 69) | 64% (35 to 85) | 43% (16 to 75) | 25% (5 to 70) |
| 2 to 5 | 79% (57 to 91) | 70% (48 to 85) | 56% (33 to 77) | 92% (65 to 99) | 90% (60 to 98) |
| 5 to 10 | 94% (81 to 98) | 90% (74 to 97) | 81% (57 to 93) | 75% (47 to 91) | 83% (55 to 95) |
| 10 or more | 100% (91 to 100) | 100% (90 to 100) | 100% (84 to 100) | 100% (76 to 100) | 93% (70 to 99) |
| Any lead | 84% (76 to 90) | 82% (74 to 88) | 78% (66 to 86) | 81% (67 to 90) | 83% (69 to 91) |

The ranges are Wilson's. They take the votes as independent of one another, which is not quite so: the votes of a country share their pollsters.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/every-distance-dark.svg">
  <img src="images/every-distance-light.svg" alt="One dot a vote, by the size of the lead, at five distances. Leads of 5 points or more held in 70 of 72 votes the day before, 61 of 64 a week before, 33 of 36 at 30 days, 21 of 24 at 60 and 24 of 27 at 90." width="760">
</picture>

Cutting the votes in other ways does not change the picture. Leaders who came first the day before the vote:

| Votes | Lead under 5 points | 5 or more |
|---|---|---|
| Parliaments | 20 of 29 | 48 of 49 |
| Presidents | 4 of 7 | 16 of 17 |
| Presidents, run-offs | 1 of 5 | 6 of 6 |
| Before 2024 | 19 of 27 | 48 of 49 |
| Since 2024 | 6 of 14 | 22 of 23 |
| Polls from EOPaOD | 9 of 12 | 23 of 23 |
| Polls from Wikipedia | 16 of 29 | 47 of 49 |
| No members of an alliance added up | 24 of 40 | 69 of 71 |

## One formula

The counts are thin, so one formula was fitted on all 361 readings that had a leader:

**chance = Φ( lead / (4.74 × days^0.096) )**

It takes the final gap as the lead plus an error, and Φ is the share of a normal curve below a point. In a spreadsheet: `=NORM.S.DIST(lead/(4.74*days^0.096),TRUE)`. What it says, with 95% ranges:

| Lead | 1 day before | 30 days | 90 days |
|---|---|---|---|
| 2 points | 66% (62 to 74) | 62% (58 to 69) | 61% (57 to 70) |
| 5 points | 85% (78 to 95) | 78% (70 to 90) | 75% (66 to 91) |
| 10 points | 98% (94 to 100) | 94% (85 to 99) | 91% (80 to 100) |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/curve-dark.svg">
  <img src="images/curve-light.svg" alt="The chance that the leader comes first rises with the lead, from 50% at no lead. For 5 points it is 85% the day before and 75% at 90 days." width="760">
</picture>

A lead is worth 90% from 6.1 points the day before (3.9 to 8.4), and from 9.4 points at 90 days (4.8 to 15.1).

The ranges come from fitting it 1,000 times on countries drawn at random, so that the votes of a country stand or fall together. No single country carries the answer: with any one left out, a lead of 5 points the day before is worth between 84% and 89%.

## How well it does

Each country was scored with a formula fitted on the other 27. The score is the average squared gap between the chance said and what happened, so lower is better:

| Way | 1 day | 7 days | 30 days | 60 days | 90 days | All |
|---|---|---|---|---|---|---|
| How often leaders usually win | 0.137 | 0.151 | 0.178 | 0.162 | 0.153 | 0.153 |
| How often leaders win in that band | 0.103 | 0.122 | 0.166 | 0.137 | 0.131 | 0.127 |
| A logistic curve for each distance | 0.107 | 0.126 | 0.156 | 0.144 | 0.145 | 0.130 |
| A formula for each distance | 0.102 | 0.119 | 0.145 | 0.135 | 0.137 | 0.122 |
| **One formula for all** | 0.103 | 0.119 | 0.145 | 0.135 | 0.133 | 0.122 |

One formula does as well as anything else tried, with only two numbers, so it was kept. Its chances also mean what they say:

| Chance said | Readings | Votes | Said, on average | Came first |
|---|---|---|---|---|
| 50 to 60% | 46 | 29 | 55% | 50% |
| 60 to 70% | 48 | 32 | 65% | 67% |
| 70 to 80% | 50 | 34 | 75% | 78% |
| 80 to 90% | 54 | 33 | 86% | 80% |
| 90 to 95% | 35 | 28 | 93% | 94% |
| 95 to 100% | 128 | 56 | 99% | 98% |

## Does the time left matter?

Less than the size of the lead does. The formula says 85% for a lead of 5 points the day before and 75% at 90 days. Even that is not proven: in 12% of the random draws, time took nothing off. Among the 29 votes read at all five distances, the leader came first in 28 the day before and in 25 at 90 days.

The votes read at 90 days are also the better-polled ones: a median of 9 pollsters in their last reading, against 5 for the others. So the early columns may flatter early leads.

## How big leads fail

Nine votes had a lead of 5 points or more that failed, at one distance or another. In six of them the winner was not even second in the polls at the time:

- **Bulgaria, November 2021.** The day before, GERB was 8.3 points ahead of the second. We Continue the Change came first, a party launched [two months earlier](https://en.wikipedia.org/wiki/We_Continue_the_Change).
- **Iceland's president, 2024.** The day before, Katrín Jakobsdóttir was 5.5 points ahead of the second. Halla Tómasdóttir won, 9 points ahead of her.
- **Slovenia, 2022.** Three months before, the Slovenian Democratic Party was 11.5 points ahead of the second. It finished 11 points behind the Freedom Movement, which took that name [two days after the reading](https://en.wikipedia.org/wiki/Freedom_Movement_%28Slovenia%29).

## Seen afterwards

These were noticed in the results and not looked for in advance, so they are hints:

- **A close third.** In 31 readings of 17 votes, the third was within 5 points of the leader. The leader came first in 11. The formula said 60%.
- **Few pollsters.** With 3 or 4 pollsters in the average, 70% of leaders came first and the formula said 80%. With 8 or more, 93% did and it said 86%.
- **Who overtakes.** 14 readings of 9 votes had a lead of 5 points or more that failed. In 9 of the 14, the winner was not the second in the polls. For smaller leads that failed, it was so in 12 of 51.

## What was tried

The bands came first, then the five ways in the table of scores. An earlier version chose the parties of every reading from the last polls before the vote. That looks ahead: it drops a candidate who led early and then withdrew. The rule above replaced it.

## Run it again

`python leads.py count` makes the counts, the formula and its scores again from [leads.csv](../results/leads.csv), which holds every reading.

`python -m pytest tests` checks the counting on made-up polls with known answers, that no reading uses a poll from its future, and that every number on these pages comes from a saved result or a named source.

## Your own polls

With polls of your own, `python leads.py read FOLDER` makes the same tables from these four:

| File | Columns |
|---|---|
| `votes.csv` | `vote`, `country`, `date`, `kind`, `polls_from`, `polls_in_seats`, `polls_source`, `result_source` |
| `polls.csv` | `vote`, `poll`, `pollster`, `end` (last day of interviews), `sample`, `left_out` (undecided taken out, in points), `party`, `share`, `figures` (how many of the poll's own figures were added up into this share) |
| `results.csv` | `vote`, `party`, `share` |
| `parties.csv` | `party`, `name` |

`polls.csv` has one row for each party of each poll. Dates are written like 2026-11-29.

## Earlier work

Will Jennings and Christopher Wlezien, [Election polling errors across time and space](https://eprints.soton.ac.uk/421260), 2018. They measured the errors of polls in 351 general elections in 45 countries and found that the recent ones were no worse than usual.

## Sources

- Polls of 35 votes: [EOPaOD](https://github.com/filipvanlaenen/eopaod) by Filip van Laenen, GPL-3.0, at the commits named in [votes.csv](../results/votes.csv)
- Polls of 78 votes: Wikipedia, CC BY-SA 4.0, at the revisions named there
- Results: Holger Döring and Philip Manow, [ParlGov](https://doi.org/10.7910/DVN/2VZ5ZC), release of 12 August 2024, and the pages named there

The tables in `results` and the charts are under the GNU GPL, version 3, because EOPaOD is. Wikipedia's licence, CC BY-SA 4.0, [allows that](https://creativecommons.org/2015/10/08/cc-by-sa-4-0-now-one-way-compatible-with-gplv3/).
