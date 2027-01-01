# What is a poll lead worth?

How often the leader in the polls comes first, by the size of the lead and the days left. `README.md` is the front page and `docs/method.md` the method.

## Commands

Python 3.12, with the packages in `requirements.txt`.

    python leads.py worth LEAD --days N    what one lead is worth
    python leads.py count                  the counts, the formula and its scores, from results/leads.csv
    python leads.py read FOLDER            results/votes.csv and results/leads.csv, from a folder of polls
    python charts.py                       the charts and the preview image, from results
    python -m pytest tests

After a change to the reading of the polls, run `read`, `count`, `charts.py` and the tests, in that order.

## Rules

- The polls stay out of Git. On the author's computer they are in `archive/`, made by `archive/export.py` from a private archive.
- The tables in `results` are written by `leads.py`, never by hand.
- A reading uses only polls known on its day.
- The pages describe votes that are over. No forecast of a coming vote goes in.
- Every number on a page comes from a table in `results`, or has its source named in `tests/test_pages.py`.
- `PRIVATE_WORDS` can point to a file outside the repository with words that must not be published, one to a line. Set it when running the tests before a push.
