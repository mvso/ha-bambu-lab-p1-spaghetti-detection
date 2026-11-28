"""The scoring of the built-in detection, and that it matches the blueprint's."""
import json
from datetime import timedelta
from pathlib import Path

import pytest
from homeassistant.util import dt as dt_util

from custom_components.bambu_lab_p1_spaghetti_detection import algorithm
from custom_components.bambu_lab_p1_spaghetti_detection.algorithm import State, Verdict
from custom_components.bambu_lab_p1_spaghetti_detection.const import NUMBER_KEYS


def test_score_is_the_sum_of_the_confidences() -> None:
    assert algorithm.score_of([]) == 0
    assert algorithm.score_of([["failure", 0.25, [0, 0, 1, 1]], ["failure", 0.5, [0, 0, 1, 1]]]) == pytest.approx(0.75)


def test_no_verdict_before_enough_pictures() -> None:
    state = State()
    for _ in range(algorithm.WARMUP_FRAMES - 1):
        assert algorithm.update(state, 0.9) is Verdict.WARMING_UP
    assert state.current_frame_number == algorithm.WARMUP_FRAMES - 1
    # The values of the verdict are left alone until then.
    assert state.adjusted_ewm_mean == 0
    assert state.thresh_warning == 0


def test_steady_score_is_not_a_failure() -> None:
    """Spaghetti that is there from the start is not a rise, so it is not reported."""
    state = State()
    verdicts = {algorithm.update(state, 0.8) for _ in range(120)}
    assert Verdict.FAILURE not in verdicts


def test_a_rise_after_a_normal_print_is_a_failure() -> None:
    state = State()
    for _ in range(60):
        assert algorithm.update(state, 0.0) is not Verdict.FAILURE
    verdicts = [algorithm.update(state, 0.9) for _ in range(30)]
    assert Verdict.FAILURE in verdicts
    assert state.normalized_p > 2 / 3


def test_resets() -> None:
    state = State(current_frame_number=50, lifetime_frame_number=500, ewm_mean=1, rolling_mean_short=1,
                  rolling_mean_long=1, normalized_p=1, adjusted_ewm_mean=1, p_sum=1, thresh_warning=0.5)
    algorithm.reset_for_new_print(state)
    assert (state.current_frame_number, state.ewm_mean, state.rolling_mean_short, state.rolling_mean_long,
            state.normalized_p, state.adjusted_ewm_mean, state.p_sum) == (0, 0, 0, 0, 0, 0, 0)
    # The lifetime count and the thresholds are kept.
    assert state.lifetime_frame_number == 500
    assert state.thresh_warning == 0.5


def test_matches_the_values_the_blueprint_gave() -> None:
    """The scoring gives the values the blueprint gave, round by round.

    golden_rounds.json was made by running the blueprint, which this calculation replaced, on the
    scores in it: a quiet print, a rise that is reported, more rises that are held back for a
    minute, and a drop. It holds all 12 values after each round.
    """
    golden = json.loads((Path(__file__).parent / "golden_rounds.json").read_text())
    state = State()
    last_notify = None
    now = dt_util.utcnow()
    reported = []
    for number, (score, expected) in enumerate(zip(golden["scores"], golden["rounds"]), start=1):
        verdict = algorithm.update(state, score)
        if verdict is Verdict.FAILURE and (last_notify is None or now - last_notify >= timedelta(minutes=1)):
            algorithm.reset_after_failure(state)
            last_notify = now
            reported.append(number)

        for key in NUMBER_KEYS:
            assert getattr(state, key) == pytest.approx(expected[key], rel=1e-9, abs=1e-9), (number, key)

    assert reported == golden["notified_in_rounds"] == [50]
