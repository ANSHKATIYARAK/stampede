"""Checks on the research model. Needs numpy (research/requirements.txt); skipped without it."""
import sys
from pathlib import Path
import pytest
np = pytest.importorskip("numpy")
sys.path.insert(0, str(Path(__file__).parent.parent / "research"))
from model import MANY, ONE, gap, simulate
from stampede.market import run

def test_same_seed_same_result():
    assert np.array_equal(simulate(50, 3, **ONE)["fall"], simulate(50, 3, **ONE)["fall"])

def test_no_effect_when_there_should_be_none():
    for kw in (dict(follow=0.), dict(impact=0.)): assert gap(200, 4, **kw)["gap"] == 0

def test_one_adviser_is_one_adviser():
    """'Same style, shared mistakes' and 'one adviser with that style' are the same market."""
    assert np.allclose(simulate(100, 5, style="same", mistakes="shared")["fall"].mean(), simulate(4000, 6, style="same", advisers=1)["fall"].mean(), atol=1.5)

def test_agrees_with_the_games_own_market():
    for share, kw in ((0, MANY), (1, ONE)):
        a, b = np.array([run(share, 300_000 + i) for i in range(400)]), simulate(4000, 7, **kw)["fall"]
        assert abs(a.mean() - b.mean()) < 4 * np.hypot(a.std() / 20, b.std() / 4000 ** .5)

def test_more_advisers_means_smaller_falls():
    f = [simulate(3000, 8, advisers=k)["fall"].mean() for k in (1, 3, 8, 40)]; assert f == sorted(f)
