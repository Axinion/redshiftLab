import numpy as np
import pytest

from redshiftlab.errors import RedshiftLabError
from redshiftlab.splits.design import (
    CONDITIONS,
    ROLES,
    assign_groups,
    fit_selection_design,
    magnitude_groups,
    make_selection,
    probabilities,
)


def test_group_allocation_is_whole_disjoint_seeded_and_order_independent():
    groups = np.repeat(np.arange(30, dtype=np.int64), np.arange(30) + 20)
    result = assign_groups(groups, seed=20261225)
    assert result == assign_groups(groups[::-1], seed=20261225)
    assert set(result.values()) == set(ROLES)
    assert all(list(result.values()).count(r) >= 2 for r in ROLES)
    assert result != assign_groups(groups, seed=17)
    with pytest.raises(RedshiftLabError):
        assign_groups(np.arange(9, dtype=np.int64), seed=1)


def test_selection_math_floors_gap_and_invalid_category():
    ids = np.arange(1000, dtype=np.int64) + 9007199254740993
    m = np.linspace(15, 25, 1000)
    state = fit_selection_design(ids, m, role="train")
    x = np.array([-1e9, state["m50"], 1e9, np.nan])
    moderate = probabilities(x, state, "moderate", role="train")
    severe = probabilities(x, state, "severe", role="calibration")
    np.testing.assert_allclose(moderate, [1, 0.625, 0.25, 1])
    np.testing.assert_allclose(severe, [1, 0.525, 0.05, 1])
    gap = probabilities(
        np.array([state["q75"], state["q75"] + 1, np.nan]), state, "support_gap", role="train"
    )
    np.testing.assert_array_equal(gap, [1, 0, 1])
    assert magnitude_groups(np.array([state["m50"], state["m50"] + 1, np.nan]), state).tolist() == [
        "r_bright",
        "r_faint",
        "invalid_r",
    ]


@pytest.mark.parametrize("role", ["test", "validation", "calibration", "adaptation"])
def test_threshold_fit_forbidden_on_nontrain(role):
    with pytest.raises(RedshiftLabError):
        fit_selection_design([1, 2, 3, 4], [1, 2, 3, 4], role=role)


@pytest.mark.parametrize("role", ["test", "validation", "adaptation"])
def test_reference_roles_cannot_be_selected(role):
    state = fit_selection_design([1, 2, 3, 4], [1, 2, 3, 4], role="train")
    with pytest.raises(RedshiftLabError):
        probabilities([1, 2, 3, 4], state, "moderate", role=role)


def test_fixed_train_thresholds_independent_seed_controls_and_identity_order():
    ids = np.arange(5000, dtype=np.int64) + 9007199254740993
    m = np.linspace(17, 24, 5000)
    state = fit_selection_design(ids, m, role="train")
    for condition in CONDITIONS:
        data, summary = make_selection(ids, m, state, condition, 17, role="train")
        replay, replay_summary = make_selection(
            ids[::-1], m[::-1], state, condition, 17, role="train"
        )
        assert summary == replay_summary
        for key in data:
            np.testing.assert_array_equal(data[key], replay[key])
        assert summary["selected_rows"] == summary["matched_control_rows"]
        assert np.all(data["acceptance_probability"][data["selected"]] > 0)
        assert summary["oracle_acceptance_ess"] <= summary["selected_rows"] + 1e-8
    a, _ = make_selection(ids, m, state, "moderate", 17, role="train")
    b, _ = make_selection(ids, m, state, "moderate", 43, role="train")
    assert not np.array_equal(a["selected"], b["selected"])
    c, _ = make_selection(ids, m, state, "moderate", 17, role="calibration")
    assert not np.array_equal(a["selected"], c["selected"])
    # Future/calibration covariates do not refit the train-only state.
    snapshot = dict(state)
    make_selection([1, 2], [100, 101], state, "severe", 17, role="calibration")
    assert state == snapshot
    with pytest.raises(RedshiftLabError):
        fit_selection_design([1, 2, 3, 4], [1, 1, 1, 1], role="train")
