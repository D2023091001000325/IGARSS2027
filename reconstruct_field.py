#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Real reconstruction experiment for IGARSS 2027 submission.

Replaces the HARD-CODED schematic curve in E:/Sumo/paper/code/
fig1_reconstruction_accuracy.py with numbers derived from actual SUMO
vehroute output (per-edge exit times), the real 610-edge curated twin,
and a reproducible three-prior constrained least-squares estimator.

Ground truth
------------
For every vehicle v and edge e on its route, the true edge travel time is
    t(v, e) = exitTimes[v, i] - exitTimes[v, i-1]   (i=0 uses depart time).
The per-edge ground-truth tau_true[e] is the (robust) mean over vehicles.

Observation model
-----------------
A sparse set of m OD pairs is sampled from the observed routes.  For each
OD pair, the route between its origin and destination is the shortest path
in free-flow travel time computed on the real directed network (Dijkstra).
The observed ETA is
    y_j = sum_{e in path_j} tau_true[e] + eps_j,   eps_j ~ N(0, sigma^2),
with sigma = eta_noise * sum_{e in path_j} tau_free[e] (default 2%).
H[j,e] = 1 iff edge e lies on path_j; H is m x n with m << n (n = 610).

Reconstruction methods
----------------------
1. ZeroFill (free-flow baseline): tau_hat[e] = tau_free[e] everywhere.
2. ClassPrior only: tau_hat[e] = tau_free[e] * (1 + r_class(e)), where
   r_class is the mean delay ratio estimated from observed ETAs on edges
   of the same highway class; unobserved classes use the global ratio.
3. Proposed (three priors): solve in delay-ratio space x >= 0 with
       tau[e] = tau_free[e] * (1 + x[e])
   minimizing
       || H tau - y ||^2
       + lambda_s * || L tau ||^2                      (graph smoothness)
       + lambda_c * sum_e ( x[e] - r_class(e) )^2       (class delay prior)
   subject to tau[e] >= tau_free[e] (OSM free-flow lower bound).
   Solved with scipy.optimize.lsq_linear (bounded least squares).

Metrics
-------
MAPE = mean_e |tau_hat[e] - tau_true[e]| / tau_true[e] * 100 (%)
ERR20 = share of edges with |tau_hat[e] - tau_true[e]| / tau_true[e] <= 20%

Usage
-----
  E:/python3146/python.exe reconstruct_field.py \
      --net E:/Sumo/data/net/nc_drivable_tls.net.xml \
      --vehroute E:/Sumo/result/202611/vehroute/vehroute_dur3600_p20.xml \
      --out-dir output/reconstruction \
      --seeds 10

Outputs
-------
  reconstruction_curve.csv      one row per (m, method): mean/std MAPE, ERR20
  reconstruction_accuracy.png   Figure 1 replacement (real data + error bars)
  reconstruction_accuracy.pdf   vector version for LaTeX
  ground_truth_edges.csv        per-edge tau_free / tau_true / class / delay ratio

NOTE: The ETA observations are simulated from the real simulator ground truth
with a calibrated noise level, because commercial-map ETA logs are not in the
shared data.  The manuscript must state this explicitly (see
manuscript_plan.md).  The network, routes, traffic and per-edge truth are real
SUMO outputs; only the ETA sampling/noise is emulated.
"""

from __future__ import annotations

import argparse
import csv
import heapq
import math
from collections import Counter, defaultdict
from pathlib import Path
from xml.etree import ElementTree as ET

import numpy as np

# Reproducible publication-style figures
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import ticker

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman"],
    "font.size": 9,
    "axes.labelsize": 10,
    "legend.fontsize": 8,
    "xtick.labelsize": 8,
    "ytick.labelsize": 8,
    "lines.linewidth": 1.5,
    "figure.dpi": 150,
})


# --------------------------------------------------------------------------- #
# Data loading
# --------------------------------------------------------------------------- #
def load_network(net_path: Path):
    """Return edge list, index maps, free-flow times, classes, and adjacency."""
    root = ET.parse(net_path).getroot()
    edges, length, speed, eclass = [], {}, {}, {}
    for e in root.findall("edge"):
        eid = e.get("id", "")
        if eid.startswith(":") or e.get("function") in ("internal", "connector"):
            continue
        lanes = e.findall("lane")
        if not lanes:
            continue
        ln = lanes[0]
        le = float(ln.get("length", "0"))
        sp = float(ln.get("speed", "0"))
        if le <= 0 or sp <= 0:
            continue
        edges.append(eid)
        length[eid] = le
        speed[eid] = sp
        eclass[eid] = e.get("type", "highway.unclassified")

    idx = {eid: i for i, eid in enumerate(edges)}
    n = len(edges)
    tau_free = np.array([length[e] / speed[e] for e in edges], dtype=float)

    # SUMO <connection> from/to are EDGE ids (not lane ids) in this network.
    adj = defaultdict(list)
    for c in root.findall("connection"):
        frm, to = c.get("from", ""), c.get("to", "")
        if frm in idx and to in idx and frm != to:
            adj[idx[frm]].append(idx[to])

    return {
        "edges": edges, "idx": idx, "n": n, "tau_free": tau_free,
        "class": [eclass[e] for e in edges], "adj": dict(adj),
        "length": length, "speed": speed,
    }


def load_ground_truth(vehroute_path: Path, net: dict):
    """
    Extract per-edge travel times from真实 SUMO vehroute exitTimes.

    Returns
    -------
    tau_true : (n,) ndarray   robust mean edge travel time
    counts   : (n,) ndarray   number of vehicle observations per edge
    routes   : list[tuple[str, tuple[int, ...]]]  (vehicle id, edge indices)
    """
    idx = net["idx"]
    n = net["n"]
    accum = defaultdict(list)
    routes: list[tuple[str, tuple[int, ...]]] = []

    for event, elem in ET.iterparse(vehroute_path, events=("end",)):
        if elem.tag != "vehicle":
            continue
        vid = elem.get("id", "")
        depart = float(elem.get("depart", "nan"))
        route = elem.find("route")
        if route is None:
            elem.clear()
            continue
        eids = route.get("edges", "").split()
        times = [float(x) for x in route.get("exitTimes", "").split()]
        if len(eids) != len(times):
            elem.clear()
            continue
        seq, prev = [], depart
        for eid, t_exit in zip(eids, times):
            if eid not in idx:
                continue
            dt = t_exit - prev
            prev = t_exit
            # Keep physically plausible values; drop zero-length/huge outliers.
            if 0 < dt < 600:
                accum[idx[eid]].append(dt)
                seq.append(idx[eid])
        if len(seq) >= 2:
            routes.append((vid, tuple(seq)))
        elem.clear()

    tau_true = np.zeros(n, dtype=float)
    counts = np.zeros(n, dtype=int)
    for i, vals in accum.items():
        vals = np.asarray(vals, dtype=float)
        # Median is the robust representative of typical edge travel time:
        # signal stops create heavy right tails that inflate the mean and
        # make MAPE dominated by a handful of queued edges.
        tau_true[i] = float(np.median(vals))
        counts[i] = len(vals)
    # Edges never observed: fall back to free flow (documented in paper).
    missing = counts == 0
    tau_true[missing] = net["tau_free"][missing]
    return tau_true, counts, routes


# --------------------------------------------------------------------------- #
# Shortest paths and observation operator
# --------------------------------------------------------------------------- #
def dijkstra(net: dict, src: int, dst: int, cost: np.ndarray) -> list[int] | None:
    """Shortest path (edge indices) from src edge to dst edge in the twin."""
    if src == dst:
        return [src]
    adj = net["adj"]
    dist = {src: 0.0}
    prev: dict[int, int] = {}
    heap = [(0.0, src)]
    while heap:
        d, u = heapq.heappop(heap)
        if d > dist.get(u, math.inf):
            continue
        if u == dst:
            break
        for v in adj.get(u, ()):
            nd = d + cost[v]
            if nd < dist.get(v, math.inf):
                dist[v] = nd
                prev[v] = u
                heapq.heappush(heap, (nd, v))
    if dst not in dist:
        return None
    path, cur = [], dst
    while cur != src:
        path.append(cur)
        cur = prev[cur]
    path.append(src)
    return path[::-1]


def sample_observations(net, tau_true, routes, m, rng, eta_noise):
    """
    Sample m OD pairs from observed routes; build H (m x n) and y (m,).

    Each OD pair's path is the free-flow shortest path on the real network.
    ETA noise is proportional to the free-flow path travel time.
    """
    n = net["n"]
    tau_free = net["tau_free"]
    usable = [seq for _, seq in routes if len(seq) >= 3]
    if len(usable) < 2:
        raise ValueError(f"Only {len(usable)} usable routes, cannot build an observation matrix")
    # Low-demand scenarios may have fewer vehicles than m. Sample with
    # replacement there and report the duplication in the output table.
    replace = len(usable) < m
    picks = [usable[i] for i in rng.choice(len(usable), size=m, replace=replace)]
    H = np.zeros((m, n), dtype=float)
    y = np.zeros(m, dtype=float)
    for j, seq in enumerate(picks):
        src, dst = seq[0], seq[-1]
        path = dijkstra(net, src, dst, tau_free)
        if path is None or len(path) < 1:
            # Rare disconnected pair: use the vehicle's actual observed path.
            path = list(dict.fromkeys(seq))
        for e in path:
            H[j, e] = 1.0
        true_path_time = float(np.sum(tau_true[path]))
        noise_sd = eta_noise * float(np.sum(tau_free[path]))
        y[j] = true_path_time + rng.normal(0.0, noise_sd)
    return H, y


# --------------------------------------------------------------------------- #
# Class-prior estimation and graph Laplacian
# --------------------------------------------------------------------------- #
def estimate_class_ratios(net, H, y):
    """
    Estimate delay ratio r = tau/tau_free - 1 from observed ETAs.

    Each path gives one aggregate ratio: y_j / (H_j . tau_free) - 1.
    An edge's ratio is the mean aggregate ratio of the paths covering it;
    a class ratio is the mean over that class's covered edges.  This is
    well-posed because the ratio is scale-free across edge lengths.
    """
    tau_free = net["tau_free"]
    classes = np.asarray(net["class"])
    free_path = H @ tau_free
    path_ratio = np.clip(y / np.maximum(free_path, 1e-6) - 1.0, 0.0, 5.0)

    edge_ratio = np.zeros(len(classes), dtype=float)
    count = np.zeros(len(classes), dtype=float)
    for j in range(H.shape[0]):
        cols = np.flatnonzero(H[j] > 0)
        if cols.size:
            edge_ratio[cols] += path_ratio[j]
            count[cols] += 1.0
    observed = count > 0
    edge_ratio[observed] /= count[observed]

    global_ratio = float(np.mean(path_ratio))
    ratios = {}
    for cls in np.unique(classes):
        mask = (classes == cls) & observed
        ratios[cls] = float(np.mean(edge_ratio[mask])) if mask.any() else global_ratio
    return ratios, global_ratio


def build_laplacian(net) -> np.ndarray:
    """Unnormalised graph Laplacian L = D - A over the directed edge graph."""
    n = net["n"]
    A = np.zeros((n, n), dtype=float)
    for u, vs in net["adj"].items():
        for v in vs:
            A[u, v] = 1.0
            A[v, u] = 1.0  # symmetrise for a well-defined smoothness penalty
    deg = A.sum(axis=1)
    return np.diag(deg) - A


# --------------------------------------------------------------------------- #
# Reconstruction estimators
# --------------------------------------------------------------------------- #
def reconstruct(net, H, y, tau_true, method, lam_s=2.0, lam_c=1.0):
    """Return tau_hat (n,) for one method."""
    tau_free = net["tau_free"]
    n = net["n"]

    if method == "zerofill":
        return tau_free.copy()

    ratios, global_ratio = estimate_class_ratios(net, H, y)
    classes = np.asarray(net["class"])
    r = np.array([ratios.get(c, global_ratio) for c in classes], dtype=float)

    if method == "classprior":
        return tau_free * (1.0 + r)

    if method == "proposed":
        from scipy.optimize import lsq_linear
        L = build_laplacian(net)
        # Solve in delay-ratio space x (tau = tau_free * (1+x)), where
        # smoothness is comparable across short and long edges.
        #   H diag(tau_free) x ~ y - H tau_free
        #   sqrt(lam_s) L x ~ 0
        #   sqrt(lam_c) x   ~ sqrt(lam_c) r_class
        Hx = H * tau_free[np.newaxis, :]
        yx = y - H @ tau_free
        A_aug = np.vstack([
            Hx,
            math.sqrt(lam_s) * L,
            math.sqrt(lam_c) * np.eye(n),
        ])
        b_aug = np.concatenate([
            yx,
            np.zeros(n),
            math.sqrt(lam_c) * r,
        ])
        # x >= 0  <=>  tau >= tau_free (OSM free-flow lower bound).
        result = lsq_linear(
            A_aug, b_aug,
            bounds=(np.zeros(n), np.full(n, 5.0)),
            method="trf", tol=1e-9, max_iter=200,
        )
        return tau_free * (1.0 + np.maximum(result.x, 0.0))

    raise ValueError(f"unknown method {method}")


def evaluate(tau_hat, tau_true):
    rel = np.abs(tau_hat - tau_true) / np.maximum(tau_true, 1e-6)
    return float(np.mean(rel) * 100.0), float(np.mean(rel <= 0.20) * 100.0)


# --------------------------------------------------------------------------- #
# Main experiment
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--net", default="E:/Sumo/data/net/nc_drivable_tls.net.xml")
    ap.add_argument("--vehroute",
                    default="E:/Sumo/result/202611/vehroute/vehroute_dur3600_p20.xml")
    ap.add_argument("--out-dir", default="output/reconstruction")
    ap.add_argument("--m-values", type=int, nargs="+",
                    default=[20, 50, 80, 100, 150, 200, 250, 300, 350, 400])
    ap.add_argument("--seeds", type=int, default=10)
    ap.add_argument("--eta-noise", type=float, default=0.02,
                    help="ETA noise as fraction of free-flow path time")
    ap.add_argument("--lam-s", type=float, default=2.0)
    ap.add_argument("--lam-c", type=float, default=1.0)
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    print("[1/5] Loading real network ...")
    net = load_network(Path(args.net))
    print(f"      edges={net['n']}, connections={sum(len(v) for v in net['adj'].values())}")

    print("[2/5] Extracting ground truth from vehroute exitTimes ...")
    tau_true, counts, routes = load_ground_truth(Path(args.vehroute), net)
    print(f"      vehicles={len(routes)}, observed edges={int((counts>0).sum())}/{net['n']}")

    # Persist per-edge ground truth for the paper's reproducibility appendix.
    with (out_dir / "ground_truth_edges.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["edge", "class", "length_m", "speed_mps",
                    "tau_free_s", "tau_true_s", "vehicle_count"])
        for i, eid in enumerate(net["edges"]):
            w.writerow([eid, net["class"][i], net["length"][eid], net["speed"][eid],
                        f"{net['tau_free'][i]:.4f}", f"{tau_true[i]:.4f}", counts[i]])

    methods = ["zerofill", "classprior", "proposed"]
    print(f"[3/5] Running reconstruction: m={args.m_values}, seeds={args.seeds} ...")
    rows = []
    for m in args.m_values:
        metrics = {mm: {"mape": [], "err20": []} for mm in methods}
        for seed in range(args.seeds):
            rng = np.random.default_rng(20261104 + seed)
            H, y = sample_observations(net, tau_true, routes, m, rng, args.eta_noise)
            for mm in methods:
                tau_hat = reconstruct(net, H, y, tau_true, mm,
                                      lam_s=args.lam_s, lam_c=args.lam_c)
                mape, err20 = evaluate(tau_hat, tau_true)
                metrics[mm]["mape"].append(mape)
                metrics[mm]["err20"].append(err20)
        for mm in methods:
            rows.append({
                "m": m, "method": mm,
                "mape_mean": float(np.mean(metrics[mm]["mape"])),
                "mape_std": float(np.std(metrics[mm]["mape"], ddof=1)),
                "err20_mean": float(np.mean(metrics[mm]["err20"])),
                "err20_std": float(np.std(metrics[mm]["err20"], ddof=1)),
            })
            print(f"      m={m:4d} {mm:11s} MAPE={rows[-1]['mape_mean']:5.2f}"
                  f"+/-{rows[-1]['mape_std']:4.2f}%  ERR20={rows[-1]['err20_mean']:5.1f}%")

    with (out_dir / "reconstruction_curve.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["m", "method", "mape_mean", "mape_std",
                                          "err20_mean", "err20_std"])
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.4f}" if isinstance(v, float) else v)
                        for k, v in r.items()})

    print("[4/5] Plotting real reconstruction-accuracy curve ...")
    style = {
        "zerofill":   ("gray", "o-",  "ZeroFill (free-flow)"),
        "classprior": ("blue", "s--", "ClassPrior only"),
        "proposed":   ("red",  "D-",  "Proposed (three priors)"),
    }
    fig, ax = plt.subplots(figsize=(5.5, 3.5))
    for mm in methods:
        sub = [r for r in rows if r["method"] == mm]
        xs = np.array([r["m"] for r in sub], dtype=float)
        ys = np.array([r["mape_mean"] for r in sub], dtype=float)
        es = np.array([r["mape_std"] for r in sub], dtype=float)
        color, fmt, label = style[mm]
        ax.errorbar(xs, ys, yerr=es, fmt=fmt, color=color, label=label,
                    capsize=3, capthick=1, elinewidth=1, markevery=2)

    ax.axvspan(min(args.m_values), 100, alpha=0.08, color="orange")
    ax.text(max(22, min(args.m_values) + 3),
            max(r["mape_mean"] + r["mape_std"] for r in rows) * 0.99,
            "sparse regime", fontsize=7, color="#B36B00", style="italic")
    ax.set_xlabel("Number of observed OD pairs (m)")
    ax.set_ylabel("Edge-level MAPE (%)")
    ax.set_xlim(min(args.m_values) * 0.8, max(args.m_values) * 1.1)
    ax.xaxis.set_major_locator(ticker.MultipleLocator(50))
    ax.yaxis.set_major_locator(ticker.MultipleLocator(5))
    ax.grid(True, linestyle=":", alpha=0.4)
    ax.legend(loc="upper right", framealpha=0.9)
    fig.tight_layout()
    fig.savefig(out_dir / "reconstruction_accuracy.pdf", bbox_inches="tight")
    fig.savefig(out_dir / "reconstruction_accuracy.png", bbox_inches="tight")

    print("[5/5] Done. Outputs in", out_dir.resolve())
    print("      reconstruction_curve.csv / reconstruction_accuracy.{png,pdf}")
    print("      ground_truth_edges.csv")
    m200 = [r for r in rows if r["m"] == 200 and r["method"] == "proposed"]
    if m200:
        print(f"      [check] m=200 proposed MAPE={m200[0]['mape_mean']:.2f}% "
              f"(initial abstract claimed 20.3%; update manuscript accordingly)")


if __name__ == "__main__":
    main()
