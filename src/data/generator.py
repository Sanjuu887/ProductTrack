"""Vectorized synthetic B2B SaaS dataset generator for ProductTrack.

Generates four internally consistent Parquet tables in data/raw/ and 200-row
inspection CSVs in data/sample/:
  - dim_users: 100,000 B2B SaaS user accounts (Jan 2024 - Jun 2025)
  - fact_experiments: randomized onboarding_v2 A/B test assignments
  - fact_events: ~1.4M-1.5M sessionized onboarding and feature usage events
  - fact_subscriptions: trial, paid conversion, upgrades/downgrades, churn, MRR

All data is synthetic and deterministic under SEED=42.
"""

from __future__ import annotations

import time
from pathlib import Path

import numpy as np
import pandas as pd

from src.utils.config import (
    CHANNELS,
    COMPANY_SIZES,
    CORE_FEATURES,
    COUNTRIES,
    DEFAULT_NUM_USERS,
    DEVICES,
    END_DATE,
    FUNNEL_STAGES,
    INDUSTRIES,
    MRR_BY_TIER,
    RAW_DIR,
    SAMPLE_DIR,
    SEED,
    START_DATE,
)


def generate_users(num_users: int, rng: np.random.Generator) -> pd.DataFrame:
    """Generate dim_users with realistic B2B SaaS firmographics and signup plans."""
    start_ts = pd.Timestamp(START_DATE)
    end_ts = pd.Timestamp(END_DATE)
    total_days = (end_ts - start_ts).days + 1

    # Slight upward growth trend in daily signups across the 18-month window
    day_indices = np.arange(total_days)
    day_weights = 0.75 + 0.50 * (day_indices / max(total_days - 1, 1))
    day_probs = day_weights / day_weights.sum()
    signup_offsets = rng.choice(day_indices, size=num_users, p=day_probs)
    signup_dates = start_ts + pd.to_timedelta(signup_offsets, unit="D")

    company_sizes = rng.choice(COMPANY_SIZES, size=num_users, p=[0.36, 0.31, 0.20, 0.13])
    industries = rng.choice(INDUSTRIES, size=num_users)
    channels = rng.choice(CHANNELS, size=num_users, p=[0.38, 0.27, 0.20, 0.15])
    countries = rng.choice(
        COUNTRIES, size=num_users, p=[0.42, 0.14, 0.10, 0.08, 0.10, 0.06, 0.05, 0.05]
    )

    # Enterprise & mid-market skew more toward trial; startups skew more toward freemium
    trial_prob = np.where(
        company_sizes == "enterprise",
        0.72,
        np.where(company_sizes == "mid-market", 0.64, np.where(company_sizes == "smb", 0.54, 0.44)),
    )
    signup_plan = np.where(rng.random(num_users) < trial_prob, "trial", "free")

    # Latent user propensity used coherently across onboarding, engagement, and retention
    channel_boost = np.select(
        [channels == "referral", channels == "partner", channels == "organic"],
        [0.10, 0.06, 0.02],
        default=-0.04,
    )
    size_boost = np.select(
        [company_sizes == "enterprise", company_sizes == "mid-market", company_sizes == "smb"],
        [0.08, 0.04, 0.00],
        default=-0.03,
    )
    latent_quality = np.clip(rng.normal(0.0, 0.12, size=num_users) + channel_boost + size_boost, -0.35, 0.35)

    return pd.DataFrame(
        {
            "user_id": [f"u_{i:06d}" for i in range(num_users)],
            "signup_date": signup_dates,
            "company_size": company_sizes,
            "industry": industries,
            "acquisition_channel": channels,
            "signup_plan": signup_plan,
            "country": countries,
            "_latent_quality": latent_quality,
        }
    )


def generate_experiments(users: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    """Assign randomized onboarding_v2 experiment to Jan-May 2025 signups.

    Assignment happens cleanly at signup/first_login (before workspace_created)
    so there is zero pre-assignment contamination.
    """
    exp_start = pd.Timestamp("2025-01-01")
    exp_end = pd.Timestamp("2025-05-31")
    eligible_mask = (users["signup_date"] >= exp_start) & (users["signup_date"] <= exp_end)
    eligible = users.loc[eligible_mask].copy()

    # Sample ~75% of eligible cohorts (roughly ~20K users) with clean 50/50 randomization
    keep_mask = rng.random(len(eligible)) < 0.72
    sampled = eligible.loc[keep_mask].copy()

    variants = rng.choice(["control", "treatment"], size=len(sampled), p=[0.5, 0.5])
    # Assigned within 1-15 minutes of signup (always prior to workspace_created)
    assigned_ts = sampled["signup_date"] + pd.to_timedelta(
        rng.integers(1, 15, size=len(sampled)), unit="m"
    )

    return pd.DataFrame(
        {
            "user_id": sampled["user_id"].values,
            "experiment_name": "onboarding_v2",
            "variant": variants,
            "assigned_ts": assigned_ts.values,
        }
    )


def simulate_onboarding_and_subscriptions(
    users: pd.DataFrame, experiments: pd.DataFrame, rng: np.random.Generator
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, np.ndarray]]:
    """Simulate strict sequential 7-stage onboarding and correlated subscriptions.

    Returns (onboarding_events_df, subscriptions_df, stage_masks).
    """
    n = len(users)
    end_cutoff = pd.Timestamp(END_DATE) + pd.Timedelta(hours=23, minutes=59, seconds=59)
    quality = users["_latent_quality"].to_numpy()
    is_trial = (users["signup_plan"] == "trial").to_numpy()

    exp_map = experiments.set_index("user_id")["variant"].to_dict()
    is_treatment = users["user_id"].map(lambda u: exp_map.get(u) == "treatment").to_numpy()

    # Base signup timestamps (randomized hour/minute within signup_date)
    signup_ts = (
        users["signup_date"].to_numpy()
        + rng.integers(0, 18 * 3600, size=n).astype("timedelta64[s]")
    )

    # Sequential conditional stage probabilities
    p_verify = np.clip(0.90 + 0.15 * quality, 0.75, 0.98)
    p_login = np.clip(0.93 + 0.10 * quality, 0.80, 0.99)
    # onboarding_v2 treatment lifts workspace_created probability by ~+5.5pp conditional on first_login
    p_workspace = np.clip(0.71 + 0.25 * quality + np.where(is_treatment, 0.055, 0.0), 0.45, 0.95)
    p_invite = np.clip(0.65 + 0.30 * quality, 0.35, 0.90)
    p_project = np.clip(0.68 + 0.28 * quality, 0.35, 0.92)
    p_core = np.clip(0.83 + 0.20 * quality, 0.55, 0.96)

    reached_signup = np.ones(n, dtype=bool)
    reached_verify = reached_signup & (rng.random(n) < p_verify)
    reached_login = reached_verify & (rng.random(n) < p_login)
    reached_workspace = reached_login & (rng.random(n) < p_workspace)
    reached_invite = reached_workspace & (rng.random(n) < p_invite)
    reached_project = reached_invite & (rng.random(n) < p_project)
    reached_core = reached_project & (rng.random(n) < p_core)

    stage_masks = {
        "signup": reached_signup,
        "email_verified": reached_verify,
        "first_login": reached_login,
        "workspace_created": reached_workspace,
        "invite_sent": reached_invite,
        "first_project": reached_project,
        "first_core_feature": reached_core,
    }

    # Strictly increasing deltas between sequential onboarding stages (in seconds)
    t0 = signup_ts
    # Ensure assigned_ts is respected: first_login occurs >= 20 minutes after signup_ts
    t1 = t0 + rng.integers(300, 3600 * 4, size=n).astype("timedelta64[s]")
    t2 = t1 + rng.integers(1200, 3600 * 8, size=n).astype("timedelta64[s]")
    # Treatment onboarding_v2 also reduces time-to-workspace slightly
    ws_max_sec = np.where(is_treatment, 3600 * 24, 3600 * 48)
    t3 = t2 + rng.integers(600, ws_max_sec, size=n).astype("timedelta64[s]")
    t4 = t3 + rng.integers(1800, 3600 * 72, size=n).astype("timedelta64[s]")
    t5 = t4 + rng.integers(1800, 3600 * 72, size=n).astype("timedelta64[s]")
    t6 = t5 + rng.integers(900, 3600 * 48, size=n).astype("timedelta64[s]")

    stage_times = [t0, t1, t2, t3, t4, t5, t6]

    # Clamp onboarding events to end_cutoff and drop any stage that would occur after end_cutoff
    # while keeping sequential mask consistent
    end_np = np.datetime64(end_cutoff)
    for idx, stage in enumerate(FUNNEL_STAGES):
        valid_time = stage_times[idx] <= end_np
        stage_masks[stage] = stage_masks[stage] & valid_time
        if idx > 0:
            prev_stage = FUNNEL_STAGES[idx - 1]
            stage_masks[stage] = stage_masks[stage] & stage_masks[prev_stage]

    # User primary device preference
    primary_device = rng.choice(DEVICES, size=n, p=[0.72, 0.20, 0.08])

    user_ids_arr = users["user_id"].to_numpy()
    event_chunks = []
    session_offset = 0

    for stage, ts_arr in zip(FUNNEL_STAGES, stage_times, strict=True):
        mask = stage_masks[stage]
        k = int(mask.sum())
        if k == 0:
            continue
        # Group signup+email_verified+first_login into initial session for early stages,
        # and distinct sessions for later milestones
        if stage in ("signup", "email_verified", "first_login"):
            sess_ids = [f"s_{idx:08d}" for idx in np.flatnonzero(mask)]
        else:
            sess_nums = np.arange(session_offset + n, session_offset + n + k)
            sess_ids = [f"s_{s:08d}" for s in sess_nums]
            session_offset += k

        event_chunks.append(
            pd.DataFrame(
                {
                    "user_id": user_ids_arr[mask],
                    "event_name": stage,
                    "event_ts": ts_arr[mask],
                    "device": primary_device[mask],
                    "session_id": sess_ids,
                }
            )
        )

    onboarding_events = pd.concat(event_chunks, ignore_index=True)

    # ── Subscriptions & Revenue ─────────────────────────────────────────────
    # Conversion happens primarily among users reaching first_project / first_core_feature
    # Trial users convert at much higher rates than free users; referral/partner & enterprise convert best
    conv_prob = np.where(
        stage_masks["first_core_feature"],
        np.where(is_trial, 0.56, 0.22),
        np.where(stage_masks["first_project"], np.where(is_trial, 0.28, 0.10), 0.0),
    )
    conv_prob = np.clip(conv_prob + 0.30 * quality, 0.0, 0.88)
    converted = rng.random(n) < conv_prob

    # Paid conversion occurs 3-28 days after signup (or after first_project)
    paid_delay_days = np.where(is_trial, rng.integers(5, 22, size=n), rng.integers(7, 35, size=n))
    paid_start_cand = users["signup_date"].to_numpy() + paid_delay_days.astype("timedelta64[D]")
    paid_valid = converted & (paid_start_cand <= np.datetime64(END_DATE))

    paid_start_dates = pd.Series(pd.NaT, index=users.index, dtype="datetime64[ns]")
    paid_start_dates.loc[paid_valid] = pd.to_datetime(paid_start_cand[paid_valid])

    # Assign plan tier ('pro' or 'enterprise') correlated with company size
    np.isin(users["company_size"].to_numpy(), ["mid-market", "enterprise"])
    ent_prob = np.where(
        users["company_size"] == "enterprise",
        0.65,
        np.where(users["company_size"] == "mid-market", 0.32, np.where(users["company_size"] == "smb", 0.12, 0.04)),
    )
    initial_paid_tier = np.where(rng.random(n) < ent_prob, "enterprise", "pro")

    initial_tier_series = pd.Series(
        np.where(paid_valid, initial_paid_tier, users["signup_plan"].to_numpy()),
        index=users.index,
    )

    # Plan upgrades & downgrades (~12% of paid users with >=60 days tenure before END_DATE)
    end_date_ts = pd.Timestamp(END_DATE)
    tenure_days = (end_date_ts - paid_start_dates).dt.days.fillna(-1).to_numpy()
    can_change = paid_valid & (tenure_days >= 60)
    change_roll = rng.random(n)
    upgrade_mask = can_change & (initial_paid_tier == "pro") & (change_roll < 0.10)
    downgrade_mask = can_change & (initial_paid_tier == "enterprise") & (change_roll < 0.07)

    plan_change_mask = upgrade_mask | downgrade_mask
    plan_change_type = np.where(upgrade_mask, "upgrade", np.where(downgrade_mask, "downgrade", None))
    plan_change_offset = rng.integers(30, np.maximum(tenure_days, 31), size=n)
    plan_change_date = pd.Series(pd.NaT, index=users.index, dtype="datetime64[ns]")
    plan_change_date.loc[plan_change_mask] = paid_start_dates.loc[plan_change_mask] + pd.to_timedelta(
        plan_change_offset[plan_change_mask], unit="D"
    )

    final_tier = initial_tier_series.copy()
    final_tier.loc[upgrade_mask] = "enterprise"
    final_tier.loc[downgrade_mask] = "pro"

    # Churn probability driven by latent quality, company size, tier, and trial vs free
    # Low-quality / startup / pro users churn more than high-quality / enterprise users
    base_churn_prob = (
        0.22
        - 0.35 * quality
        - np.where(final_tier == "enterprise", 0.07, 0.0)
        + np.where(users["company_size"] == "startup", 0.05, 0.0)
        - np.where(stage_masks["first_core_feature"], 0.04, 0.0)
    )
    base_churn_prob = np.clip(base_churn_prob, 0.05, 0.45)

    eligible_churn = paid_valid & (tenure_days >= 35)
    churned = eligible_churn & (rng.random(n) < base_churn_prob)

    max_cancel_days = np.maximum(tenure_days, 31)
    cancel_offset = rng.integers(25, np.minimum(max_cancel_days, 210), size=n)
    cancel_cand = paid_start_dates + pd.to_timedelta(cancel_offset, unit="D")
    # Ensure cancel occurs after any plan change
    cancel_cand = cancel_cand.where(
        plan_change_date.isna() | (cancel_cand > plan_change_date),
        plan_change_date + pd.Timedelta(days=15),
    )
    churned = churned & (cancel_cand <= end_date_ts)

    cancel_dates = pd.Series(pd.NaT, index=users.index, dtype="datetime64[ns]")
    cancel_dates.loc[churned] = cancel_cand.loc[churned]

    plan_mrr = final_tier.map(MRR_BY_TIER).astype(float)
    active_mrr = np.where(paid_valid & (~churned), plan_mrr, 0.0)
    trial_start_dates = pd.Series(
        np.where(is_trial, users["signup_date"], pd.NaT), index=users.index, dtype="datetime64[ns]"
    )

    subs_df = pd.DataFrame(
        {
            "user_id": users["user_id"],
            "trial_start_date": trial_start_dates,
            "paid_start_date": paid_start_dates,
            "cancel_date": cancel_dates,
            "plan_tier": final_tier,
            "initial_paid_tier": np.where(paid_valid, initial_paid_tier, None),
            "plan_change_type": plan_change_type,
            "plan_change_date": plan_change_date,
            "plan_mrr": plan_mrr,
            "active_mrr": active_mrr,
            "mrr": active_mrr,  # alias preserved for backward compatibility
        }
    )

    return onboarding_events, subs_df, stage_masks


def simulate_engagement_events(
    users: pd.DataFrame,
    subs: pd.DataFrame,
    stage_masks: dict[str, np.ndarray],
    rng: np.random.Generator,
    session_start_idx: int = 500_000,
) -> pd.DataFrame:
    """Generate ~1.0M sessionized product engagement events using vectorized NumPy.

    Engagement intensity correlates with onboarding depth, paid status, and
    decays realistically prior to cancellation (no events generated post-cancel).
    """
    n = len(users)
    end_np = np.datetime64(pd.Timestamp(END_DATE) + pd.Timedelta(hours=23, minutes=59, seconds=59))

    signup_np = users["signup_date"].to_numpy().astype("datetime64[s]")
    cancel_np = subs["cancel_date"].to_numpy().astype("datetime64[s]")
    is_paid = subs["paid_start_date"].notna().to_numpy()
    is_churned = subs["cancel_date"].notna().to_numpy()
    quality = users["_latent_quality"].to_numpy()

    # Active lifetime window end per user
    user_end = np.where(is_churned, cancel_np, end_np)
    avail_days = np.maximum(
        ((user_end - signup_np).astype("timedelta64[D]").astype(np.int64)), 1
    )

    # Number of post-onboarding sessions per user depends on funnel stage & paid status
    lam_sessions = np.where(
        is_paid & (~is_churned),
        12.5,
        np.where(
            is_paid & is_churned,
            6.0,
            np.where(
                stage_masks["first_core_feature"],
                7.2,
                np.where(stage_masks["workspace_created"], 3.8, 1.0),
            ),
        ),
    )
    lam_sessions = np.clip(lam_sessions * (1.0 + 0.8 * quality) * np.minimum(avail_days / 85.0, 1.45), 0.25, 24.0)
    sessions_per_user = rng.poisson(lam_sessions)
    total_sessions = int(sessions_per_user.sum())

    if total_sessions == 0:
        return pd.DataFrame(columns=["user_id", "event_name", "event_ts", "device", "session_id"])

    # Repeat user attributes per session
    sess_user_idx = np.repeat(np.arange(n), sessions_per_user)
    sess_avail_days = avail_days[sess_user_idx]
    sess_is_churned = is_churned[sess_user_idx]
    sess_is_paid = is_paid[sess_user_idx]
    sess_signup = signup_np[sess_user_idx]

    # Sample day offset using Beta distribution:
    # - Retained/free users show realistic early decay (Beta(0.75, 1.8) for free, Beta(0.95, 1.15) for active paid)
    # - Churned users cluster earlier and fade out before cancel_date (Beta(0.8, 2.5))
    u_beta = np.where(
        sess_is_churned,
        rng.beta(0.80, 2.50, size=total_sessions),
        np.where(sess_is_paid, rng.beta(0.95, 1.15, size=total_sessions), rng.beta(0.65, 2.10, size=total_sessions)),
    )
    day_offsets = np.floor(u_beta * sess_avail_days).astype(np.int64)
    day_offsets = np.clip(day_offsets, 0, np.maximum(sess_avail_days - 1, 0))
    sec_offsets = rng.integers(60, 86400, size=total_sessions)
    sess_ts = sess_signup + day_offsets.astype("timedelta64[D]") + sec_offsets.astype("timedelta64[s]")
    sess_ts = np.minimum(sess_ts, user_end[sess_user_idx])

    # Events per session: 1 to 4 events
    events_per_sess = rng.choice([1, 2, 3, 4], size=total_sessions, p=[0.42, 0.33, 0.17, 0.08])
    total_events = int(events_per_sess.sum())

    ev_sess_idx = np.repeat(np.arange(total_sessions), events_per_sess)
    ev_user_idx = sess_user_idx[ev_sess_idx]
    ev_ts = sess_ts[ev_sess_idx] + rng.integers(0, 900, size=total_events).astype("timedelta64[s]")
    ev_ts = np.minimum(ev_ts, user_end[ev_user_idx])

    # Feature mix differs between paid/retained vs free/churned users
    ev_is_paid = sess_is_paid[ev_sess_idx]
    ev_is_churned = sess_is_churned[ev_sess_idx]

    # Pre-sample core features
    paid_probs = [0.22, 0.24, 0.14, 0.14, 0.09, 0.07, 0.10]
    free_probs = [0.24, 0.23, 0.08, 0.06, 0.04, 0.09, 0.26]
    churn_probs = [0.26, 0.20, 0.06, 0.04, 0.03, 0.11, 0.30]

    feat_paid = rng.choice(CORE_FEATURES, size=total_events, p=paid_probs)
    feat_free = rng.choice(CORE_FEATURES, size=total_events, p=free_probs)
    feat_churn = rng.choice(CORE_FEATURES, size=total_events, p=churn_probs)
    event_names = np.where(ev_is_churned, feat_churn, np.where(ev_is_paid, feat_paid, feat_free))

    devices = rng.choice(DEVICES, size=total_events, p=[0.72, 0.20, 0.08])
    user_ids = users["user_id"].to_numpy()[ev_user_idx]
    sess_ids = [f"s_{session_start_idx + s:08d}" for s in ev_sess_idx]

    return pd.DataFrame(
        {
            "user_id": user_ids,
            "event_name": event_names,
            "event_ts": pd.to_datetime(ev_ts),
            "device": devices,
            "session_id": sess_ids,
        }
    )


def generate_all(
    num_users: int = DEFAULT_NUM_USERS,
    seed: int = SEED,
    raw_dir: Path = RAW_DIR,
    sample_dir: Path = SAMPLE_DIR,
) -> dict[str, pd.DataFrame]:
    """Generate and persist all ProductTrack raw Parquet tables and sample CSVs."""
    t_start = time.perf_counter()
    rng = np.random.default_rng(seed)

    print(f"Generating ProductTrack synthetic SaaS data (users={num_users:,}, seed={seed})...")
    users_full = generate_users(num_users, rng)
    experiments = generate_experiments(users_full, rng)
    onboarding_events, subs, stage_masks = simulate_onboarding_and_subscriptions(
        users_full, experiments, rng
    )
    engagement_events = simulate_engagement_events(users_full, subs, stage_masks, rng)

    # Combine and assign deterministic event_id
    events = pd.concat([onboarding_events, engagement_events], ignore_index=True)
    events = events.sort_values(["user_id", "event_ts", "event_name"], kind="mergesort").reset_index(drop=True)
    events.insert(0, "event_id", [f"e_{i:08d}" for i in range(len(events))])

    # Drop internal helper column before persisting dim_users
    users = users_full.drop(columns=["_latent_quality"])

    raw_dir.mkdir(parents=True, exist_ok=True)
    sample_dir.mkdir(parents=True, exist_ok=True)

    tables = {
        "dim_users": users,
        "fact_events": events,
        "fact_subscriptions": subs,
        "fact_experiments": experiments,
    }

    for name, df in tables.items():
        df.to_parquet(raw_dir / f"{name}.parquet", index=False)
        df.head(200).to_csv(sample_dir / f"{name}_sample.csv", index=False)
        print(f"  {name}: {len(df):,} rows saved")

    elapsed = time.perf_counter() - t_start
    print(f"Done in {elapsed:.2f}s -> {raw_dir}")
    return tables


def main() -> None:
    generate_all()


if __name__ == "__main__":
    main()
