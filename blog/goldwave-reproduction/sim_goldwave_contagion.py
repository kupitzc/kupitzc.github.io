#!/usr/bin/env python3
"""Stylized theoretical network threshold simulation for Appendix A of:
'High-Coherence Epistemic Packets, Complex Contagion, and Non-Coercive Tail-Probability
Correction: Evaluating the Goldwave Hypothesis' (GOLDWAVE v0.9, Held Draft).

EXPLICIT EPISTEMIC SCOPE:
  This script is a PURELY THEORETICAL stylized agent-based threshold model
  (Granovetter, 1978; Centola & Macy, 2007; Watts & Dodds, 2007). It fits NO
  empirical diffusion data and does NOT estimate the real-world probability that
  any essay collection will trigger a societal cascade.

  Mechanistic limits encoded directly in the specification:
    1. Thresholds, network ties, and community boundaries are synthetic; tie
       strength, trust, truth value, critique, error correction, diversity,
       polarization, and competing signals are NOT modeled.
    2. The feedback term q(t) = q_max * (1 - exp(-12 * max(0, f_t - f_0))) is an
       ASSUMED ADOPTION-LINKED THRESHOLD REDUCTION depending solely on total
       adopter fraction f_t (30 adopters across 30 communities and 30 adopters
       across 2 communities produce the exact same q). Holding graph and
       thresholds fixed, q_max > 0 can only weakly add adopters relative to
       q_max = 0 by induction on synchronous updates. A rumor assigned the same
       parameters yields identical trajectories.
    3. Both horizons are reported for every run:
         - Step-40 horizon: state after at most 40 synchronous update steps
           (or earlier if fixed-point stabilization occurred at t <= 40).
         - Fixed-point stabilization: state when consecutive synchronous updates
           produce identical adoption sets (certified fixed point because
           adoption is irreversible and q depends only on the current adopted
           set; starting from 5 seeds in N=600, at most 596 checks are needed).
    4. All reported percentages are computed from unrounded simulation arrays.
       5th-95th percentiles summarize dispersion across simulated runs, not
       sampling uncertainty about the mean; Monte Carlo standard errors (MCSE)
       are reported separately.

Experimental blocks saved to goldwave_sim_v1_summary.json:
  1. original_five_regimes (SEED=20261210, M=200 runs/regime):
     Exact RNG-stream replay of the five original bundled regimes (R1, R2, R3,
     R4, and Higher-Threshold 0.36 arm) with BOTH step-40 and fixed-point
     horizons, raw counts, unique cross-edge counts, q_last_used vs q_at_40 vs
     q_at_stable, and separate active-community counts.
  2. paired_original_generator (seeds 20261211 & 20261212, M=400 runs/cell):
     Paired design sharing local graphs, threshold vectors, and random seed
     sets within replicate across:
       - Crossed 2x2 topology (scattered vs ring offsets 1 & 2) x seeding
         (scattered vs first 5 in community 0) at mean threshold 0.28, lift 0.
       - Same-threshold null vs +0.08 assumed adoption-linked reduction
         comparisons at mean threshold 0.28 AND mean threshold 0.36 (plus the
         remaining 0.28 lift=0.08 cells for completeness).
  3. paired_matched_840_edges (seeds 20261211 & 20261213, M=400 runs/cell):
     Crossed 2x2 topology x seeding at mean threshold 0.28, lift 0, sampling
     EXACTLY 840 unique cross-community edges in every replicate (14 unique
     edges per ordered ring pair (c, c+1) and (c, c+2), vs 840 distinct edges
     drawn without replacement from all cross-community dyads), with paired
     contrasts and paired MCSEs (ring effect under scattered seeding, ring
     effect under clustered seeding, and difference-in-differences interaction).
"""

from __future__ import annotations

import json
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

SEED = 20261210
PAIRED_THRESHOLD_SEED = 20261211
PAIRED_ORIG_GRAPH_SEED = 20261212
PAIRED_MATCHED_GRAPH_SEED = 20261213

HERE = Path(__file__).resolve().parent
OUT_JSON = HERE / "goldwave_sim_v1_summary.json"

N_COMM = 30
COMM_SIZE = 20
N_AGENTS = N_COMM * COMM_SIZE  # 600 agents
N_RUNS_ORIGINAL = 200
N_RUNS_PAIRED = 400
STEP_CAP = 40
MAX_FIXED_POINT_CHECKS = N_AGENTS + 2  # Upper bound > 596 strictly needed
SEED_COUNT = 5  # 5 / 600 = 0.8333...%
ATTEMPTED_CROSS_PER_RING_PAIR = 14
TARGET_CROSS_EDGES = N_COMM * 2 * ATTEMPTED_CROSS_PER_RING_PAIR  # 840
KAPPA = 12.0
MIN_EXPOSURES = 2

COMM_OF_NODE = np.arange(N_AGENTS, dtype=int) // COMM_SIZE


def build_network(rng: np.random.Generator, wide_bridges: bool) -> list[np.ndarray]:
    """Build modular community graph using the original with-replacement cross-edge generator.

    Within each of the 30 communities of 20 agents, internal edges form i.i.d.
    with p = 0.42 (expected within-community degree ~7.98).

    Cross-community links attempt 840 draws into sets (so repeat draws collapse):
      - wide_bridges=True: 14 attempted edges per ordered ring pair (c, c+1) and
        (c, c+2) mod 30 (60 ordered pairs x 14 attempts = 840 attempts; yields
        mean ~826.5 unique cross-edges).
      - wide_bridges=False: 840 attempted cross-community edges scattered
        uniformly at random across distinct community pairs (yields mean ~838.0
        unique cross-edges).
    """
    adj = [set() for _ in range(N_AGENTS)]
    for c in range(N_COMM):
        members = np.arange(c * COMM_SIZE, (c + 1) * COMM_SIZE)
        for i in members:
            for j in members:
                if i < j and rng.random() < 0.42:
                    adj[i].add(j)
                    adj[j].add(i)

    if wide_bridges:
        for c in range(N_COMM):
            for offset in (1, 2):
                c2 = (c + offset) % N_COMM
                m1 = np.arange(c * COMM_SIZE, (c + 1) * COMM_SIZE)
                m2 = np.arange(c2 * COMM_SIZE, (c2 + 1) * COMM_SIZE)
                for _ in range(ATTEMPTED_CROSS_PER_RING_PAIR):
                    u = int(rng.choice(m1))
                    v = int(rng.choice(m2))
                    adj[u].add(v)
                    adj[v].add(u)
    else:
        for _ in range(TARGET_CROSS_EDGES):
            c1 = int(rng.integers(0, N_COMM))
            c2 = int(rng.integers(0, N_COMM - 1))
            if c2 >= c1:
                c2 += 1
            u = int(c1 * COMM_SIZE + rng.integers(0, COMM_SIZE))
            v = int(c2 * COMM_SIZE + rng.integers(0, COMM_SIZE))
            adj[u].add(v)
            adj[v].add(u)

    return [np.array(sorted(s), dtype=int) for s in adj]


def build_equal_edge_network(replicate_idx: int, wide_bridges: bool) -> list[np.ndarray]:
    """Build modular graph with shared local ties and EXACTLY 840 unique cross-edges.

    Uses deterministic seed [PAIRED_MATCHED_GRAPH_SEED, replicate_idx] so the
    within-community graph is identical across wide_bridges=False and True.
    """
    rng = np.random.default_rng([PAIRED_MATCHED_GRAPH_SEED, replicate_idx])
    adj = [set() for _ in range(N_AGENTS)]

    def add_edge(u: int, v: int) -> None:
        adj[u].add(v)
        adj[v].add(u)

    tri_u, tri_v = np.triu_indices(COMM_SIZE, 1)
    for c in range(N_COMM):
        keep = rng.random(len(tri_u)) < 0.42
        for j, k in zip(tri_u[keep], tri_v[keep]):
            add_edge(c * COMM_SIZE + int(j), c * COMM_SIZE + int(k))

    if wide_bridges:
        for c in range(N_COMM):
            for offset in (1, 2):
                c2 = (c + offset) % N_COMM
                for t in rng.choice(COMM_SIZE * COMM_SIZE, ATTEMPTED_CROSS_PER_RING_PAIR, replace=False):
                    t_int = int(t)
                    add_edge(c * COMM_SIZE + t_int // COMM_SIZE, c2 * COMM_SIZE + t_int % COMM_SIZE)
    else:
        cu, cv = np.triu_indices(N_COMM, 1)
        n_comm_pairs = len(cu)  # 435
        dyads_per_pair = COMM_SIZE * COMM_SIZE  # 400
        for t in rng.choice(n_comm_pairs * dyads_per_pair, TARGET_CROSS_EDGES, replace=False):
            t_int = int(t)
            pair_idx = t_int // dyads_per_pair
            rem = t_int % dyads_per_pair
            add_edge(
                int(cu[pair_idx]) * COMM_SIZE + rem // COMM_SIZE,
                int(cv[pair_idx]) * COMM_SIZE + rem % COMM_SIZE,
            )

    return [np.array(sorted(s), dtype=int) for s in adj]


def pack_graph(adj: list[np.ndarray]) -> tuple[np.ndarray, np.ndarray, np.ndarray, int]:
    """Pack adjacency list into flat edge arrays for exact, fast synchronous updates."""
    deg = np.array([len(nbrs) for nbrs in adj], dtype=int)
    rows = np.repeat(np.arange(N_AGENTS, dtype=int), deg)
    cols = np.concatenate(adj) if int(deg.sum()) > 0 else np.empty(0, dtype=int)
    unique_cross_edges = int(np.sum(COMM_OF_NODE[rows] != COMM_OF_NODE[cols])) // 2
    return rows, cols, deg, unique_cross_edges


def compute_q(adopted_share: float, assumed_reduction_max: float) -> float:
    """Assumed adoption-linked threshold reduction (depends solely on total share)."""
    if assumed_reduction_max <= 0.0:
        return 0.0
    return float(
        assumed_reduction_max * (1.0 - np.exp(-12.0 * max(0.0, adopted_share - SEED_COUNT / N_AGENTS)))
    )


def run_trajectory(
    packed_graph: tuple[np.ndarray, np.ndarray, np.ndarray, int],
    theta: np.ndarray,
    seeds: np.ndarray,
    assumed_reduction_max: float,
    min_exposures: int = MIN_EXPOSURES,
) -> dict:
    """Run one deterministic synchronous trajectory to certified fixed-point stabilization.

    Records BOTH the step-40 snapshot (or earlier convergence state) and the
    certified fixed-point state, computing q on the exact state as well as the
    last-used q at step 40 to expose the one-step lag in v1.
    """
    rows, cols, deg, unique_cross_edges = packed_graph
    denom = np.maximum(deg, 1)

    adopted = np.zeros(N_AGENTS, dtype=bool)
    adopted[seeds] = True

    snap_40: dict | None = None

    for t in range(1, MAX_FIXED_POINT_CHECKS):
        q_used = compute_q(float(adopted.mean()), assumed_reduction_max)
        eff_theta = np.clip(theta - q_used, 0.05, 0.98)

        k_active = np.bincount(rows, weights=adopted[cols], minlength=N_AGENTS)
        new_adopted = adopted | ((k_active >= min_exposures) & ((k_active / denom) >= eff_theta))

        if np.array_equal(new_adopted, adopted):
            share_stable = float(adopted.mean())
            q_stable = compute_q(share_stable, assumed_reduction_max)
            active_comms_stable = int(np.unique(COMM_OF_NODE[adopted]).size)
            if snap_40 is None:
                snap_40 = {
                    "share_at_40": share_stable,
                    "q_last_used_at_40": q_used,
                    "q_at_40": q_stable,
                    "active_communities_at_40": active_comms_stable,
                    "converged_by_40": True,
                }
            return {
                **snap_40,
                "share_stable": share_stable,
                "q_at_stable": q_stable,
                "active_communities_stable": active_comms_stable,
                "steps_including_fixed_point_check": t,
                "still_growing_after_40": share_stable > snap_40["share_at_40"],
                "unique_cross_edges": unique_cross_edges,
            }

        adopted = new_adopted
        if t == STEP_CAP:
            share_40 = float(adopted.mean())
            snap_40 = {
                "share_at_40": share_40,
                "q_last_used_at_40": q_used,
                "q_at_40": compute_q(share_40, assumed_reduction_max),
                "active_communities_at_40": int(np.unique(COMM_OF_NODE[adopted]).size),
                "converged_by_40": False,
            }

    raise RuntimeError("Trajectory did not reach fixed point within upper bound.")


def one_sided_95_upper_bound_zero(n: int) -> float:
    """Exact one-sided 95% Clopper-Pearson upper bound when 0 of n events occur: 1 - 0.05^(1/n)."""
    return float(1.0 - (0.05 ** (1.0 / n)))


def summarize_records(records: list[dict]) -> dict:
    """Aggregate raw trajectory records with dual horizons, exact counts, and unrounded-derived stats."""
    n = len(records)
    s40 = np.array([r["share_at_40"] for r in records], dtype=float)
    sst = np.array([r["share_stable"] for r in records], dtype=float)
    q_last = np.array([r["q_last_used_at_40"] for r in records], dtype=float)
    q_40 = np.array([r["q_at_40"] for r in records], dtype=float)
    q_st = np.array([r["q_at_stable"] for r in records], dtype=float)
    edges = np.array([r["unique_cross_edges"] for r in records], dtype=float)
    steps = np.array([r["steps_including_fixed_point_check"] for r in records], dtype=int)
    comms40 = np.array([r["active_communities_at_40"] for r in records], dtype=int)
    commsst = np.array([r["active_communities_stable"] for r in records], dtype=int)
    growing = np.array([r["still_growing_after_40"] for r in records], dtype=bool)
    conv40 = np.array([r["converged_by_40"] for r in records], dtype=bool)
    reached_final_40 = ~growing

    def horizon_block(shares: np.ndarray, comms: np.ndarray) -> dict:
        c_le_05 = int(np.sum(shares <= 0.05))
        c_ge_25 = int(np.sum(shares >= 0.25))
        c_ge_50 = int(np.sum(shares >= 0.50))
        c_one_comm = int(np.sum(comms == 1))
        mean_val = float(np.mean(shares))
        mcse_mean = float(np.std(shares, ddof=1) / np.sqrt(n))
        p25 = c_ge_25 / n
        mcse_p25 = float(np.sqrt(p25 * (1.0 - p25) / n))
        block = {
            "mean_share": round(mean_val, 6),
            "mean_share_pct_2dp": round(mean_val * 100.0, 2),
            "mean_share_pct_1dp": round(mean_val * 100.0, 1),
            "mcse_mean_share": round(mcse_mean, 6),
            "median_share": round(float(np.median(shares)), 6),
            "q05_run_share": round(float(np.quantile(shares, 0.05)), 6),
            "q95_run_share": round(float(np.quantile(shares, 0.95)), 6),
            "count_share_le_5pct": c_le_05,
            "prop_share_le_5pct": round(c_le_05 / n, 6),
            "count_share_ge_25pct": c_ge_25,
            "prop_share_ge_25pct": round(p25, 6),
            "mcse_prop_ge_25pct": round(mcse_p25, 6),
            "count_share_ge_50pct": c_ge_50,
            "prop_share_ge_50pct": round(c_ge_50 / n, 6),
            "mean_active_communities": round(float(np.mean(comms)), 4),
            "count_single_community_only": c_one_comm,
            "prop_single_community_only": round(c_one_comm / n, 6),
        }
        if c_ge_25 == 0:
            ub = one_sided_95_upper_bound_zero(n)
            block["one_sided_95pct_binomial_upper_bound_ge_25pct"] = round(ub, 6)
            block["one_sided_95pct_binomial_upper_bound_ge_25pct_pct"] = round(ub * 100.0, 2)
        return block

    return {
        "runs": n,
        "mean_unique_cross_edges": round(float(np.mean(edges)), 4),
        "min_unique_cross_edges": int(np.min(edges)),
        "max_unique_cross_edges": int(np.max(edges)),
        "count_fixed_point_certified_by_step_40": int(np.sum(conv40)),
        "count_reached_final_set_by_step_40": int(np.sum(reached_final_40)),
        "count_still_growing_after_step_40": int(np.sum(growing)),
        "mean_steps_including_fixed_point_check": round(float(np.mean(steps)), 4),
        "max_steps_including_fixed_point_check": int(np.max(steps)),
        "mean_q_last_used_at_40": round(float(np.mean(q_last)), 6),
        "mean_q_at_40": round(float(np.mean(q_40)), 6),
        "mean_q_at_stable": round(float(np.mean(q_st)), 6),
        "step_40_horizon": horizon_block(s40, comms40),
        "fixed_point_stable": horizon_block(sst, commsst),
    }


def paired_contrast(a: np.ndarray, b: np.ndarray) -> dict:
    """Compute paired difference mean(b - a) and paired MCSE."""
    diff = np.asarray(b, dtype=float) - np.asarray(a, dtype=float)
    mean_d = float(np.mean(diff))
    mcse_d = float(np.std(diff, ddof=1) / np.sqrt(len(diff)))
    return {
        "difference": round(mean_d, 6),
        "difference_pp": round(mean_d * 100.0, 2),
        "paired_mcse": round(mcse_d, 6),
        "paired_mcse_pp": round(mcse_d * 100.0, 2),
    }


def run_original_five_regimes() -> dict:
    """Exact RNG replay of the five original 200-run regimes (SEED=20261210)."""
    rng = np.random.default_rng(SEED)
    specs = [
        ("R1_higher_threshold_038_ring_clustered_static", 0.38, True, 0.0, True),
        ("R2_lower_threshold_028_scattered_links_scattered_seeds_static", 0.28, False, 0.0, False),
        ("R3_lower_threshold_028_ring_clustered_static", 0.28, True, 0.0, True),
        ("R4_lower_threshold_028_ring_clustered_lift_008", 0.28, True, 0.08, True),
        ("H_higher_threshold_036_ring_clustered_lift_008", 0.36, True, 0.08, True),
    ]
    results = {}
    for key, mean_th, wide_bridges, lift, clustered in specs:
        a_beta = max(0.8, mean_th * KAPPA)
        b_beta = max(0.8, (1.0 - mean_th) * KAPPA)
        recs = []
        for _ in range(N_RUNS_ORIGINAL):
            packed = pack_graph(build_network(rng, wide_bridges=wide_bridges))
            theta = rng.beta(a_beta, b_beta, size=N_AGENTS)
            seeds = np.arange(SEED_COUNT, dtype=int) if clustered else rng.choice(N_AGENTS, size=SEED_COUNT, replace=False)
            recs.append(run_trajectory(packed, theta, seeds, lift))
        results[key] = {
            "parameters": {
                "base_threshold_mean": mean_th,
                "topology": "ring_offsets_1_2" if wide_bridges else "scattered_random_cross_links",
                "seeding": "first_5_in_community_0" if clustered else "5_uniform_random_nodes",
                "assumed_adoption_linked_reduction_max": lift,
                "min_exposures": MIN_EXPOSURES,
            },
            **summarize_records(recs),
        }
    return results


def run_paired_original_generator() -> dict:
    """400-run paired crossed 2x2 + same-threshold null-vs-lift comparisons (original generator)."""
    buckets: dict[tuple[float, int, int, float], list[dict]] = {}
    for i in range(N_RUNS_PAIRED):
        r = np.random.default_rng([PAIRED_THRESHOLD_SEED, i])
        random_seeds = r.choice(N_AGENTS, size=SEED_COUNT, replace=False)
        params = [(m, r.beta(m * KAPPA, (1.0 - m) * KAPPA, size=N_AGENTS)) for m in (0.28, 0.36)]
        for w in (0, 1):
            packed = pack_graph(build_network(np.random.default_rng([PAIRED_ORIG_GRAPH_SEED, i]), bool(w)))
            for m, theta in params:
                for c in (0, 1):
                    if m == 0.36 and not (w and c):
                        continue
                    seeds = np.arange(SEED_COUNT, dtype=int) if c else random_seeds
                    for lift in (0.0, 0.08):
                        key = (m, w, c, lift)
                        buckets.setdefault(key, []).append(run_trajectory(packed, theta, seeds, lift))

    cells = {}
    for (m, w, c, lift), recs in buckets.items():
        topo_lbl = "ring" if w else "scattered"
        seed_lbl = "clustered" if c else "scattered"
        lift_lbl = "lift008" if lift > 0 else "lift000"
        cell_name = f"th{int(round(m * 100)):03d}_{topo_lbl}_{seed_lbl}_{lift_lbl}"
        cells[cell_name] = summarize_records(recs)

    def ge25_vec(key: tuple[float, int, int, float], stable: bool = False) -> np.ndarray:
        field = "share_stable" if stable else "share_at_40"
        return np.array([r[field] >= 0.25 for r in buckets[key]], dtype=float)

    def share_vec(key: tuple[float, int, int, float], stable: bool = False) -> np.ndarray:
        field = "share_stable" if stable else "share_at_40"
        return np.array([r[field] for r in buckets[key]], dtype=float)

    contrasts = {
        "lift_008_vs_000_at_threshold_036_ring_clustered": {
            "ge_25pct_step_40": paired_contrast(ge25_vec((0.36, 1, 1, 0.0), False), ge25_vec((0.36, 1, 1, 0.08), False)),
            "ge_25pct_stable": paired_contrast(ge25_vec((0.36, 1, 1, 0.0), True), ge25_vec((0.36, 1, 1, 0.08), True)),
            "mean_share_step_40": paired_contrast(share_vec((0.36, 1, 1, 0.0), False), share_vec((0.36, 1, 1, 0.08), False)),
            "mean_share_stable": paired_contrast(share_vec((0.36, 1, 1, 0.0), True), share_vec((0.36, 1, 1, 0.08), True)),
        },
        "lift_008_vs_000_at_threshold_028_ring_clustered": {
            "ge_25pct_step_40": paired_contrast(ge25_vec((0.28, 1, 1, 0.0), False), ge25_vec((0.28, 1, 1, 0.08), False)),
            "ge_25pct_stable": paired_contrast(ge25_vec((0.28, 1, 1, 0.0), True), ge25_vec((0.28, 1, 1, 0.08), True)),
            "mean_share_step_40": paired_contrast(share_vec((0.28, 1, 1, 0.0), False), share_vec((0.28, 1, 1, 0.08), False)),
            "mean_share_stable": paired_contrast(share_vec((0.28, 1, 1, 0.0), True), share_vec((0.28, 1, 1, 0.08), True)),
        },
    }
    return {"runs_per_cell": N_RUNS_PAIRED, "cells": cells, "paired_contrasts": contrasts}


def run_paired_matched_840_edges() -> dict:
    """400-run crossed 2x2 topology x seeding with EXACTLY 840 unique cross-edges (mean threshold 0.28, lift 0)."""
    buckets: dict[tuple[int, int], list[dict]] = {(0, 0): [], (0, 1): [], (1, 0): [], (1, 1): []}

    for i in range(N_RUNS_PAIRED):
        r = np.random.default_rng([PAIRED_THRESHOLD_SEED, i])
        random_seeds = r.choice(N_AGENTS, size=SEED_COUNT, replace=False)
        theta = r.beta(0.28 * KAPPA, 0.72 * KAPPA, size=N_AGENTS)
        for w in (0, 1):
            packed = pack_graph(build_equal_edge_network(i, bool(w)))
            assert packed[3] == TARGET_CROSS_EDGES, f"Expected 840 cross-edges, got {packed[3]}"
            for c in (0, 1):
                seeds = np.arange(SEED_COUNT, dtype=int) if c else random_seeds
                buckets[(w, c)].append(run_trajectory(packed, theta, seeds, 0.0))

    label_map = {
        (0, 0): "scattered_links_scattered_seeds",
        (0, 1): "scattered_links_clustered_seeds",
        (1, 0): "ring_links_scattered_seeds",
        (1, 1): "ring_links_clustered_seeds",
    }
    cells = {label_map[k]: summarize_records(v) for k, v in buckets.items()}

    def interaction_block(field: str, threshold_test: bool) -> dict:
        if threshold_test:
            a, b, c, d = [
                np.array([r[field] >= 0.25 for r in buckets[k]], dtype=float)
                for k in ((0, 0), (0, 1), (1, 0), (1, 1))
            ]
        else:
            a, b, c, d = [
                np.array([r[field] for r in buckets[k]], dtype=float)
                for k in ((0, 0), (0, 1), (1, 0), (1, 1))
            ]
        did = (d - b) - (c - a)
        return {
            "ring_vs_scattered_under_scattered_seeds": paired_contrast(a, c),
            "ring_vs_scattered_under_clustered_seeds": paired_contrast(b, d),
            "diff_in_diff_topology_x_seeding": {
                "difference": round(float(np.mean(did)), 6),
                "difference_pp": round(float(np.mean(did)) * 100.0, 2),
                "paired_mcse": round(float(np.std(did, ddof=1) / np.sqrt(len(did))), 6),
                "paired_mcse_pp": round(float(np.std(did, ddof=1) / np.sqrt(len(did))) * 100.0, 2),
            },
        }

    return {
        "runs_per_cell": N_RUNS_PAIRED,
        "exact_unique_cross_edges": TARGET_CROSS_EDGES,
        "base_threshold_mean": 0.28,
        "assumed_adoption_linked_reduction_max": 0.0,
        "cells": cells,
        "paired_contrasts": {
            "ge_25pct_step_40": interaction_block("share_at_40", True),
            "ge_25pct_stable": interaction_block("share_stable", True),
            "mean_share_step_40": interaction_block("share_at_40", False),
            "mean_share_stable": interaction_block("share_stable", False),
        },
    }


def main() -> None:
    original = run_original_five_regimes()
    paired_orig = run_paired_original_generator()
    paired_eq = run_paired_matched_840_edges()

    payload = {
        "metadata": {
            "schema_version": "goldwave_sim_summary_v1.1_r07_rectified",
            "generated_utc": datetime.now(timezone.utc).isoformat(),
            "status": "PURELY THEORETICAL STYLIZED THRESHOLD SIMULATION (NO EMPIRICAL FIT)",
            "environment": {
                "python_version": sys.version.split()[0],
                "numpy_version": np.__version__,
                "platform": platform.platform(),
                "rng_bit_generator": "PCG64",
            },
            "seeds": {
                "original_five_regimes": SEED,
                "paired_thresholds_and_random_seeds": PAIRED_THRESHOLD_SEED,
                "paired_original_generator_graphs": PAIRED_ORIG_GRAPH_SEED,
                "paired_matched_840_edge_graphs": PAIRED_MATCHED_GRAPH_SEED,
            },
            "model_constants": {
                "n_agents": N_AGENTS,
                "n_communities": N_COMM,
                "comm_size": COMM_SIZE,
                "seed_count": SEED_COUNT,
                "within_community_edge_prob": 0.42,
                "attempted_cross_edges_per_ring_pair": ATTEMPTED_CROSS_PER_RING_PAIR,
                "target_cross_edges": TARGET_CROSS_EDGES,
                "beta_concentration_kappa": KAPPA,
                "min_exposures_complex_contagion": MIN_EXPOSURES,
                "step_cap": STEP_CAP,
            },
            "interpretation_notes": {
                "horizons": (
                    "Every regime reports BOTH (a) step_40_horizon (adoption share at step 40 "
                    "or earlier stabilization) and (b) fixed_point_stable (certified fixed point "
                    "where consecutive synchronous updates yield identical adoption sets)."
                ),
                "q_definition": (
                    "q(t) is an assumed adoption-linked threshold reduction computed solely from "
                    "total adopter share f_t. Holding graph and thresholds fixed, positive q_max "
                    "can only weakly increase adoption by induction; a rumor with identical "
                    "parameters behaves identically. mean_q_last_used_at_40 records the lagged q "
                    "applied at step 40; mean_q_at_40 and mean_q_at_stable evaluate q on the "
                    "exact recorded states."
                ),
                "percentiles_note": (
                    "q05_run_share and q95_run_share are the 5th and 95th percentiles across "
                    "simulated runs (dispersion across artificial realizations), NOT confidence "
                    "intervals for the Monte Carlo mean (for which mcse_* fields are reported)."
                ),
                "share_le_5pct_note": (
                    "share_le_5pct counts runs ending with <= 30 adopters (5% of 600), which can "
                    "span multiple communities of 20; genuine single-community confinement is "
                    "counted separately via count_single_community_only and mean_active_communities."
                ),
            },
        },
        "original_five_regimes": original,
        "paired_original_generator": paired_orig,
        "paired_matched_840_edges": paired_eq,
    }

    OUT_JSON.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote rectified stylized simulation summary: {OUT_JSON}")

    print("\n=== Original 5 Regimes (M=200) ===")
    for k, v in original.items():
        s40 = v["step_40_horizon"]
        sst = v["fixed_point_stable"]
        print(
            f"{k}: edges={v['mean_unique_cross_edges']:.2f} | "
            f"mean40={s40['mean_share_pct_2dp']:.2f}% -> stable={sst['mean_share_pct_2dp']:.2f}% | "
            f">=25: {s40['count_share_ge_25pct']}->{sst['count_share_ge_25pct']} | "
            f">=50: {s40['count_share_ge_50pct']}->{sst['count_share_ge_50pct']} | "
            f"growing>40: {v['count_still_growing_after_step_40']} | maxStep={v['max_steps_including_fixed_point_check']} | "
            f"qLast={v['mean_q_last_used_at_40']:.6f} qAt40={v['mean_q_at_40']:.6f}"
        )

    print("\n=== Paired Matched-840 2x2 (M=400, mean_th=0.28, lift=0) ===")
    for k, v in paired_eq["cells"].items():
        s40 = v["step_40_horizon"]
        sst = v["fixed_point_stable"]
        print(
            f"{k}: >=25 (step40)={s40['count_share_ge_25pct']}/400 ({s40['prop_share_ge_25pct']*100:.2f}%), "
            f"mean40={s40['mean_share_pct_2dp']:.2f}% -> stable={sst['mean_share_pct_2dp']:.2f}%"
        )
    pc = paired_eq["paired_contrasts"]["ge_25pct_step_40"]
    print(
        f"Matched-840 contrasts (>=25% at step 40): "
        f"ring|scattered={pc['ring_vs_scattered_under_scattered_seeds']['difference_pp']:+.2f} pp "
        f"(MCSE {pc['ring_vs_scattered_under_scattered_seeds']['paired_mcse_pp']:.2f} pp), "
        f"ring|clustered={pc['ring_vs_scattered_under_clustered_seeds']['difference_pp']:+.2f} pp "
        f"(MCSE {pc['ring_vs_scattered_under_clustered_seeds']['paired_mcse_pp']:.2f} pp), "
        f"DiD={pc['diff_in_diff_topology_x_seeding']['difference_pp']:+.2f} pp "
        f"(MCSE {pc['diff_in_diff_topology_x_seeding']['paired_mcse_pp']:.2f} pp)"
    )

    print("\n=== Paired Null vs +0.08 Assumed Reduction (Original Generator, M=400, Ring+Clustered) ===")
    for th_lbl in ("th036", "th028"):
        c0 = paired_orig["cells"][f"{th_lbl}_ring_clustered_lift000"]
        c8 = paired_orig["cells"][f"{th_lbl}_ring_clustered_lift008"]
        print(
            f"{th_lbl}: lift=0 -> >=25: {c0['step_40_horizon']['count_share_ge_25pct']}/400 "
            f"(mean40={c0['step_40_horizon']['mean_share_pct_2dp']:.2f}% -> stable={c0['fixed_point_stable']['mean_share_pct_2dp']:.2f}%) | "
            f"lift=0.08 -> >=25: {c8['step_40_horizon']['count_share_ge_25pct']}/400 "
            f"(mean40={c8['step_40_horizon']['mean_share_pct_2dp']:.2f}% -> stable={c8['fixed_point_stable']['mean_share_pct_2dp']:.2f}%)"
        )


if __name__ == "__main__":
    main()
