"""Tests for the vectorized synthetic SaaS data generator."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from src.data.generator import (
    generate_all,
    generate_experiments,
    generate_users,
    simulate_engagement_events,
    simulate_onboarding_and_subscriptions,
)
from src.utils.config import CHANNELS, COMPANY_SIZES, FUNNEL_STAGES, INDUSTRIES, MRR_BY_TIER


@pytest.fixture
def sample_bundle():
    rng = np.random.default_rng(123)
    users_full = generate_users(200, rng)
    experiments = generate_experiments(users_full, rng)
    onboarding_events, subs, stage_masks = simulate_onboarding_and_subscriptions(
        users_full, experiments, rng
    )
    engagement_events = simulate_engagement_events(users_full, subs, stage_masks, rng)
    events = pd.concat([onboarding_events, engagement_events], ignore_index=True)
    events.insert(0, "event_id", [f"e_{i:08d}" for i in range(len(events))])
    return users_full.drop(columns=["_latent_quality"]), events, subs, experiments, stage_masks


def test_users_schema_and_domains(sample_bundle):
    users, *_ = sample_bundle
    assert len(users) == 200
    assert users["user_id"].is_unique
    assert set(users["company_size"]).issubset(set(COMPANY_SIZES))
    assert set(users["industry"]).issubset(set(INDUSTRIES))
    assert set(users["acquisition_channel"]).issubset(set(CHANNELS))
    assert set(users["signup_plan"]).issubset({"free", "trial"})


def test_funnel_strict_sequential_and_monotonic(sample_bundle):
    _, events, _, _, stage_masks = sample_bundle
    counts = [int(stage_masks[s].sum()) for s in FUNNEL_STAGES]
    assert counts[0] == 200
    for i in range(1, len(counts)):
        assert counts[i] <= counts[i - 1]

    # Verify timestamp monotonicity per user across onboarding stages
    funnel_ev = events[events["event_name"].isin(FUNNEL_STAGES)]
    piv = funnel_ev.pivot_table(index="user_id", columns="event_name", values="event_ts", aggfunc="min")
    for i in range(1, len(FUNNEL_STAGES)):
        prev_s, curr_s = FUNNEL_STAGES[i - 1], FUNNEL_STAGES[i]
        if prev_s in piv.columns and curr_s in piv.columns:
            both = piv[curr_s].notna() & piv[prev_s].notna()
            assert (piv.loc[both, curr_s] >= piv.loc[both, prev_s]).all()


def test_subscriptions_consistency(sample_bundle):
    users, events, subs, *_ = sample_bundle
    assert len(subs) == len(users)
    assert set(subs["plan_mrr"].unique()).issubset(set(MRR_BY_TIER.values()))

    churned = subs[subs["cancel_date"].notna()]
    assert (churned["active_mrr"] == 0).all()
    assert (churned["plan_mrr"] > 0).all()
    assert (churned["cancel_date"] > churned["paid_start_date"]).all()

    # No events should be emitted after cancel_date
    ev_cancel = events.merge(churned[["user_id", "cancel_date"]], on="user_id", how="inner")
    if not ev_cancel.empty:
        assert (ev_cancel["event_ts"] <= ev_cancel["cancel_date"] + pd.Timedelta(hours=23, minutes=59, seconds=59)).all()


def test_experiment_assignment_precedes_activation(sample_bundle):
    _, events, _, exps, _ = sample_bundle
    if exps.empty:
        pytest.skip("No users in Jan-May 2025 window for small random sample.")
    ws = events[events["event_name"] == "workspace_created"][["user_id", "event_ts"]]
    merged = exps.merge(ws, on="user_id", how="inner")
    assert (merged["event_ts"] >= merged["assigned_ts"]).all()


def test_generate_all_writes_parquet_and_samples(tmp_path):
    raw_dir = tmp_path / "raw"
    sample_dir = tmp_path / "sample"
    tables = generate_all(num_users=100, seed=7, raw_dir=raw_dir, sample_dir=sample_dir)
    for name in ("dim_users", "fact_events", "fact_subscriptions", "fact_experiments"):
        assert (raw_dir / f"{name}.parquet").exists()
        assert (sample_dir / f"{name}_sample.csv").exists()
        assert len(tables[name]) > 0
