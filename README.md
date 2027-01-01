# What is a poll lead worth?

[![tests](https://github.com/gwbertucci/poll-leads/actions/workflows/tests.yml/badge.svg)](https://github.com/gwbertucci/poll-leads/actions/workflows/tests.yml)

A party leads the polls by 4 points with a month to go. How often does the leader come first? To find out, this project looks at 113 national votes in 28 European countries, nearly all since 2017, and the 4,793 polls before them.

**The answer: the day before the vote, a lead of less than 2 points is a coin toss, and one of 5 points or more almost always holds.** Of 72 leads that large, 70 held.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/images/day-before-dark.svg">
  <img src="docs/images/day-before-light.svg" alt="The day before the vote, by the size of the lead: 10 of 22 leaders came first with less than 2 points, 15 of 19 with 2 to 5, 32 of 34 with 5 to 10, and 38 of 38 with 10 or more." width="760">
</picture>

- **Three months before the vote, most big leads already held:** 24 of 27. [The counts for the days in between](docs/method.md#the-counts) are on the method page.
- **When a big lead failed, the winner was often not even second in the polls.** That was so in six of the nine votes where one did. In Bulgaria in November 2021, GERB was 8.3 points ahead the day before, and a party launched [two months earlier](https://en.wikipedia.org/wiki/We_Continue_the_Change) came first.

## Ask about any lead

For 4 points with a month to go:

```
$ python leads.py worth 4 --days 30
A lead of 4 points, 30 days before the vote: the leader comes first about 73 times in 100.
95% range: 66 to 84.
Counted 30 days before the vote: 9 of 16 leaders ahead by 2 to 5 points came first.
```

The chance comes from one formula, fitted on all the votes together. It was checked on countries it had not seen: where it said 70 to 80%, the leader came first 78% of the time.

To try another lead, with Python 3.12:

```
git clone https://github.com/gwbertucci/poll-leads
cd poll-leads
pip install -r requirements.txt
python leads.py worth 6 --days 14
```

## What to be careful with

- **This describes votes that are over.** The bands and the formula were chosen on these same votes, and nothing here forecasts a coming one.
- **The formula looks only at the gap to the second.** When a third contender was within 5 points of the leader, only 11 of 31 leaders came first. The formula said 60%. It is also too sure when the average has only 3 or 4 pollsters.
- **Some votes are missing.** 35 of the period's 148 votes had too few polls, or none that could be read.

## How it was made

I did this with Claude. I chose which votes to cover and signed off on how the polls were read. Claude suggested the question, wrote the code and did the counting.

## Method, data and licence

[The method](docs/method.md) has the formula, how it was checked and what else was tried. Every lead is in [results/leads.csv](results/leads.csv), and every vote, with its sources, in [results/votes.csv](results/votes.csv). The polls themselves are not here, only the averages made from them.

Polls: [EOPaOD](https://github.com/filipvanlaenen/eopaod) by Filip van Laenen for 35 votes, Wikipedia's tables for 78. Results: [ParlGov](https://doi.org/10.7910/DVN/2VZ5ZC) and the pages named in `votes.csv`.

The code is under the [MIT licence](LICENSE). The tables and charts are under the [GNU GPL, version 3](results/LICENSE), because EOPaOD is.
