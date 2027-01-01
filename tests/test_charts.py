"""The charts are the ones the results give, and what a reader takes off them is what the results say."""
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import charts  # noqa: E402
import leads  # noqa: E402

NAMES = sorted(charts.CHARTS)
YES, NO = charts.THEMES["light"]["yes"], charts.THEMES["light"]["no"]


def picture(name, theme="light"):
    return (ROOT / f"docs/images/{name}-{theme}.svg").read_text(encoding="utf-8")


def readings():
    return leads.with_a_leader(pd.read_csv(ROOT / "results/leads.csv"))


def texts(name):
    return [(float(x), float(y), words, anchor) for x, y, anchor, words in re.findall(r'<text x="([-\d.]+)" y="([-\d.]+)" [^>]*text-anchor="(\w+)">([^<]*)</text>', picture(name))]


def test_the_published_charts_are_the_ones_the_results_give(tmp_path):
    charts.draw(ROOT, tmp_path)
    made = {x.name: x.read_text(encoding="utf-8") for x in tmp_path.glob("*.svg")}
    held = {x.name: x.read_text(encoding="utf-8") for x in (ROOT / "docs/images").glob("*.svg")}
    assert made.keys() == held.keys() and len(made) == 2 * len(NAMES)
    number = re.compile(r"-?\d+\.\d+")
    for name in made:  # the last digit of a place on the page may differ from one computer to another
        assert number.sub("#", made[name]) == number.sub("#", held[name]), name
        assert np.allclose([float(x) for x in number.findall(made[name])], [float(x) for x in number.findall(held[name])], atol=0.11), name


@pytest.mark.parametrize("name", NAMES)
def test_light_and_dark_differ_only_in_colour(name):
    drawn = []
    for theme, colours in charts.THEMES.items():
        drawing = picture(name, theme)
        for role, colour in colours.items():
            drawing = drawing.replace(colour, role)
        assert not re.search(r"#[0-9a-f]{6}", drawing)
        drawn.append(drawing)
    assert drawn[0] == drawn[1]


@pytest.mark.parametrize("name", NAMES)
def test_nothing_is_drawn_outside_the_picture(name):
    height = float(re.search(r'viewBox="0 0 760 (\d+)"', picture(name))[1])
    for x, y, words, anchor in texts(name):
        wide = (8.6 if y == 20 else 6.9) * len(words) + 4
        left = x - {"start": 0, "middle": wide / 2, "end": wide}[anchor]
        assert left >= -4 and left + wide <= 764 and 0 < y <= height, words
    for x, y in re.findall(r'<circle cx="([\d.]+)" cy="([\d.]+)"', picture(name)):
        assert 0 < float(x) < 760 and 0 < float(y) < height


def dots(name):
    """(x, y, whether the leader came first) of every dot but the two of the key."""
    full = [(float(x), float(y), True) for x, y in re.findall(rf'<circle cx="([\d.]+)" cy="([\d.]+)" r="[\d.]+" fill="{YES}"/>', picture(name))]
    rings = [(float(x), float(y), False) for x, y in re.findall(rf'<circle cx="([\d.]+)" cy="([\d.]+)" r="[\d.]+" fill="#ffffff" stroke="{NO}"', picture(name))]
    return [d for d in full + rings if d[1] != 66]


def test_the_day_before_shows_every_vote_in_its_band():
    # The edges of the bands are the upright lines under the floor: read each dot against them, as a person would.
    edges = sorted({float(x) for x, z in re.findall(r'<path d="M([\d.]+) 318\.0L([\d.]+) 352\.0"', picture("day-before")) if x == z})
    held = readings()
    held = held[held.days == 1]
    shown = [(sum(x > e for e in edges) - 1, first) for x, _, first in dots("day-before")]
    truth = [(list(leads.BANDS).index(leads.band(lead)), won == "yes") for lead, won in zip(held.lead, held.came_first)]
    assert len(edges) == 4 and sorted(shown) == sorted(truth)
    assert len({(x, y) for x, y, _ in dots("day-before")}) == len(held)


def test_every_distance_shows_every_vote_in_its_column():
    ticks = sorted((x, float(words)) for x, y, words, anchor in texts("every-distance") if anchor == "middle")
    (a, low), (b, high) = ticks[0], ticks[-1]
    floors = [float(y) for y in re.findall(r'<path d="M128\.0 ([\d.]+)L756\.0 \1"', picture("every-distance"))]
    assert len(floors) == len(leads.DAYS)
    shown = sorted((leads.DAYS[next(i for i, f in enumerate(floors) if y < f)], int(low + (x - a) / (b - a) * (high - low)), first) for x, y, first in dots("every-distance"))
    held = readings()
    assert shown == sorted((days, min(int(lead), charts.LAST), won == "yes") for days, lead, won in zip(held.days, held.lead, held.came_first))


def test_the_curve_is_the_formula():
    across = sorted((x, float(words)) for x, y, words, anchor in texts("curve") if y == 320)
    up = sorted((y - 4.5, float(words.rstrip("%")) / 100) for x, y, words, anchor in texts("curve") if anchor == "end" and words.endswith("%"))
    place = lambda ticks: lambda v: ticks[0][1] + (v - ticks[0][0]) / (ticks[-1][0] - ticks[0][0]) * (ticks[-1][1] - ticks[0][1])  # noqa: E731
    lead, chance = place(across), place(up)
    lines = re.findall(r'<path d="M([^"]+)" fill="none"', picture("curve"))
    for line, days in zip(lines, (90, 1)):
        for point in line.split("L"):
            x, y = (float(v) for v in point.split())
            assert chance(y) == pytest.approx(leads.worth(max(lead(x), 1e-9), days)[0], abs=0.002) if round(lead(x), 2) in (0, 2, 5, 10, 20) else True
    assert len(lines) == 2


def test_the_preview_is_the_size_that_github_asks_for():
    data = (ROOT / "docs/images/preview.png").read_bytes()
    assert (int.from_bytes(data[16:20], "big"), int.from_bytes(data[20:24], "big")) == (1280, 640) and len(data) < 1_000_000
