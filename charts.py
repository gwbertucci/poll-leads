"""The charts of README.md and docs/method.md, drawn from the published results, once for each GitHub theme.

preview() draws docs/images/preview.png, the picture that a link to the repository shows when it is shared."""
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np
import pandas as pd

import leads

FONT = '-apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif'
THEMES = {
    "light": {"ink": "#191919", "second": "#59636e", "yes": "#257de0", "no": "#f47230", "rest": "#a3abb5", "grid": "#dfe3e8", "surface": "#ffffff"},
    "dark": {"ink": "#efefef", "second": "#9198a1", "yes": "#338ced", "no": "#e76624", "rest": "#6b747e", "grid": "#30363d", "surface": "#0d1117"},
}
WIDTH = 760
LAST = 25  # leads of this many points or more share the last column


class Picture:
    def __init__(self, colours, title, subtitle):
        self.colours, self.title, self.parts = colours, title, []
        self.text(0, 20, title, 16, weight=600)
        self.text(0, 41, subtitle, colour="second")

    def text(self, x, y, words, size=13, colour="ink", weight=400, anchor="start"):
        self.parts.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" fill="{self.colours[colour]}" text-anchor="{anchor}">{escape(words)}</text>')

    def line(self, x1, y1, x2, y2, colour, width=1.0):
        self.parts.append(f'<path d="M{x1:.1f} {y1:.1f}L{x2:.1f} {y2:.1f}" stroke="{self.colours[colour]}" stroke-width="{width}" stroke-linecap="round"/>')

    def curve(self, points, colour):
        self.parts.append(f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in points)}" fill="none" stroke="{self.colours[colour]}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')

    def area(self, points, colour):
        self.parts.append(f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in points)}z" fill="{self.colours[colour]}" fill-opacity="0.18"/>')

    def vote(self, x, y, r, first):
        """A full dot for a leader who came first, a ring for one who did not, so that colour is not the only sign."""
        if first:
            self.parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{self.colours["yes"]}"/>')
        else:
            wide = round(r * 0.45, 1)
            self.parts.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r - wide / 2:.1f}" fill="{self.colours["surface"]}" stroke="{self.colours["no"]}" stroke-width="{wide}"/>')

    def svg(self, height, words):
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{height}" viewBox="0 0 {WIDTH} {height}" role="img" font-family=\'{FONT}\'>\n'
                f"<title>{escape(self.title)}</title>\n<desc>{escape(words)}</desc>\n" + "\n".join(self.parts) + "\n</svg>\n")


def scale(low, high, start, end):
    return lambda value: start + (value - low) / (high - low) * (end - start)


def published(root, name):
    return pd.read_csv(root / "results" / f"{name}.csv")


def stacks(table, days):
    """Column by column of one point, the votes of one distance, those whose leader came first at the bottom."""
    rows = table[table.days == days].assign(column=lambda x: np.minimum(x.lead // 1, LAST).astype(int), missed=lambda x: x.came_first == "no")
    return {column: here.sort_values(["missed", "lead"]) for column, here in rows.groupby("column")}


def day_before(root, colours):
    table, counts = leads.with_a_leader(published(root, "leads")), published(root, "counts")
    counts = counts[(counts.group == "all") & (counts.days == 1)].set_index("lead")
    p = Picture(colours, "The day before the vote, a lead of 5 points or more almost always held", f"{counts.loc['any'].votes} national votes in {table.country.nunique()} European countries, one dot each, placed by the leader's lead in points")
    p.vote(6, 66, 6, True)
    p.text(19, 70.5, "the leader came first")
    p.vote(176, 66, 6, False)
    p.text(189, 70.5, "somebody else did")
    x, floor, r, step = scale(0, LAST + 1, 4, WIDTH - 4), 318, 7, 16
    for column, here in stacks(table, 1).items():
        for i, row in enumerate(here.itertuples()):
            at = x(column + 0.5), floor - 12 - i * step
            p.vote(*at, r, row.came_first == "yes")
            if row.came_first == "no" and row.lead >= 5:
                where = row.country + ("'s president" if row.kind.startswith("president") else "") + f", {pd.Timestamp(row.date):%B %Y}"
                p.text(at[0] + 13, at[1] + 4.5, f"{where}: {row.lead:.1f} points")
    p.line(x(0), floor, x(LAST + 1), floor, "second")
    words = []
    for name, (low, high) in leads.BANDS.items():
        a, b = x(low), x(min(high, LAST + 1))
        p.line(a, floor, a, floor + 34, "second")
        p.text(a + 5, floor + 17, name, colour="second")
        p.text(a + 5, floor + 34, f"{counts.loc[name].came_first} of {counts.loc[name].votes}", weight=600)
        words.append(f"{name} points: {counts.loc[name].came_first} of {counts.loc[name].votes} leaders came first.")
    p.text(WIDTH - 4, floor + 17, f"the last column: {LAST} or more", colour="second", anchor="end")
    return p.svg(floor + 42, " ".join(words))


def every_distance(root, colours):
    table = leads.with_a_leader(published(root, "leads"))
    p = Picture(colours, "The size of the lead matters far more than the time left", "Each dot is one vote, placed by the leader's lead in points. Fewer votes have enough polls early on")
    p.vote(5, 66, 5, True)
    p.text(17, 70.5, "the leader came first")
    p.vote(173, 66, 5, False)
    p.text(185, 70.5, "somebody else did")
    x, r, step, y, words = scale(0, LAST + 1, 128, WIDTH - 4), 3.5, 8.5, 82, []
    for days in leads.DAYS:
        columns = stacks(table, days)
        y += max(len(here) for here in columns.values()) * step + 16
        for column, here in columns.items():
            for i, row in enumerate(here.itertuples()):
                p.vote(x(column + 0.5), y - 6 - i * step, r, row.came_first == "yes")
        p.line(128, y, WIDTH - 4, y, "second")
        held = table[(table.days == days) & (table.lead >= 5)]
        won = int((held.came_first == "yes").sum())
        p.text(0, y - 20, f"{days} day{'s' * (days != 1)} before", 14, weight=600)
        p.text(0, y - 3, f"5 or more: {won} of {len(held)}", 12, "second")
        words.append(f"{days} days before: {won} of {len(held)} leads of 5 points or more held.")
    for value in (0, 2, 5, 10, 15, 20, LAST):
        p.text(x(value), y + 18, f"{value}" if value < LAST else f"{LAST}+", colour="second", anchor="middle" if value < LAST else "start")
    return p.svg(round(y + 26), " ".join(words))


def curve(root, colours):
    formula, counts = published(root, "formula"), published(root, "counts")
    a, b = formula.loc[formula.what == "fit", ["a", "b"]].iloc[0]
    many = formula[formula.what == "resample"]
    p = Picture(colours, "What a lead is worth, by one formula", "Chance that the leader comes first, with 95% ranges, by the lead in points")
    x, y, at = scale(0, 20, 44, 740), scale(0.5, 1, 300, 72), np.linspace(0, 20, 81)
    for value in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        p.line(44, y(value), 740, y(value), "grid")
        p.text(36, y(value) + 4.5, f"{value:.0%}", colour="second", anchor="end")
    for value in (0, 5, 10, 15, 20):
        p.text(x(value), 320, f"{value}", colour="second", anchor="middle")
    words = []
    for days, colour in ((90, "rest"), (1, "yes")):
        every = np.array([leads.chance(at, days, q.a, q.b) for q in many.itertuples()])
        low, high = np.percentile(every, [2.5, 97.5], axis=0)
        p.area([*zip(x(at), y(low)), *zip(x(at)[::-1], y(high)[::-1])], colour)
        p.curve([*zip(x(at), y(leads.chance(at, days, a, b)))], colour)
        words.append(f"{days} days before, a lead of 5 points: {leads.chance(5, days, a, b):.0%}.")
    p.text(x(4.2) - 6, y(leads.chance(4.2, 1, a, b)) - 12, "the day before", 14, weight=600, anchor="end")
    p.text(x(8.2) + 6, y(leads.chance(8.2, 90, a, b)) + 22, "90 days before", 14, weight=600)
    return p.svg(330, " ".join(words))


CHARTS = {"day-before": day_before, "every-distance": every_distance, "curve": curve}


def draw(root, folder=None):
    folder = folder or root / "docs/images"
    for name, chart in CHARTS.items():
        for theme, colours in THEMES.items():
            (folder / f"{name}-{theme}.svg").write_text(chart(Path(root), colours), encoding="utf-8", newline="\n")


def preview(root):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    colours, table = THEMES["light"], leads.with_a_leader(published(root, "leads"))
    counts = published(root, "counts")
    counts = counts[(counts.group == "all") & (counts.days == 1)].set_index("lead")
    with plt.rc_context({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"]}):
        figure = plt.figure(figsize=(12.8, 6.4), dpi=100, facecolor=colours["surface"])
        page = figure.add_axes((0, 0, 1, 1), xlim=(0, 1280), ylim=(640, 0))
        page.axis("off")
        write = lambda x, y, words, size=17, colour="ink", **more: page.text(x, y, words, size=size, color=colours[colour], **more)  # noqa: E731
        write(70, 104, "What is a poll lead worth?", 42, weight="bold")
        write(70, 154, "The day before the vote, less than 2 points is a coin toss. 5 or more almost always holds", 21)
        x, floor = scale(0, LAST + 1, 70, 1210), 500
        for column, here in stacks(table, 1).items():
            for i, row in enumerate(here.itertuples()):
                first = row.came_first == "yes"
                page.plot([x(column + 0.5)], [floor - 16 - i * 23], "o", markersize=14 if first else 11.5, color=colours["yes" if first else "surface"], markeredgecolor=colours["yes" if first else "no"], markeredgewidth=0 if first else 3.2)
        page.plot([x(0), x(LAST + 1)], [floor, floor], color=colours["second"], linewidth=1.5)
        for name, (low, _) in leads.BANDS.items():
            page.plot([x(low), x(low)], [floor, floor + 53], color=colours["second"], linewidth=1.5)
            write(x(low) + 8, floor + 24, name, 14, "second")
            write(x(low) + 8, floor + 49, f"{counts.loc[name].came_first} of {counts.loc[name].votes}", 14.5, weight="bold")
        for at, first, words in ((740, True, "the leader came first"), (990, False, "somebody else did")):
            page.plot([at], [222], "o", markersize=14 if first else 11.5, color=colours["yes" if first else "surface"], markeredgecolor=colours["yes" if first else "no"], markeredgewidth=0 if first else 3.2)
            write(at + 16, 228, words, 15)
        write(1210, floor + 24, f"the last column: {LAST} or more", 14, "second", ha="right")
        write(70, 606, f"The leader's lead in the polls, in points. {counts.loc['any'].votes} votes in {table.country.nunique()} European countries, one dot each", 15, "second")
        figure.savefig(root / "docs/images/preview.png", facecolor=colours["surface"])
        plt.close(figure)


if __name__ == "__main__":
    draw(Path(__file__).resolve().parent)
    preview(Path(__file__).resolve().parent)
