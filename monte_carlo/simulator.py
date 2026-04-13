import numpy as np
from scipy.linalg import cholesky
import time


class MonteCarloSimulator:
    def __init__(self, assets, correlation_matrix, initial_wealth, annual_expenses=0):
        self.assets = assets
        self.initial_wealth = initial_wealth
        self.annual_expenses = annual_expenses

        n = len(assets)
        corr = np.array(correlation_matrix, dtype=float)
        corr = (corr + corr.T) / 2  # enforce symmetry

        # Nudge to positive-definite if needed
        min_eig = np.min(np.linalg.eigvalsh(corr))
        if min_eig < 1e-8:
            corr += (-min_eig + 1e-6) * np.eye(n)

        self.L = cholesky(corr, lower=True)

    def simulate_paths(self, years=30, num_paths=1000):
        t0 = time.perf_counter()

        dt = 1 / 12
        months = years * 12
        num_assets = len(self.assets)

        weights = np.array([a["weight"] for a in self.assets], dtype=float)
        weights /= weights.sum()  # normalise

        mus    = np.array([a["mu"]    for a in self.assets], dtype=float)
        sigmas = np.array([a["sigma"] for a in self.assets], dtype=float)

        drift       = (mus - 0.5 * sigmas ** 2) * dt
        shock_coeff = sigmas * np.sqrt(dt)

        monthly_expenses = self.annual_expenses / 12

        # ── vectorised simulation ──────────────────────────────────────────
        wealth = np.empty((num_paths, months + 1), dtype=np.float64)
        wealth[:, 0] = self.initial_wealth

        for t in range(months):
            Z      = np.random.standard_normal((num_paths, num_assets))
            Z_corr = Z @ self.L.T
            ret    = np.exp(drift + shock_coeff * Z_corr) - 1
            port_ret = ret @ weights
            wealth[:, t + 1] = np.maximum(
                wealth[:, t] * (1.0 + port_ret) - monthly_expenses, 0.0
            )

        final = wealth[:, -1]

        # ── fan-chart bands (downsampled to ≤ 120 points) ─────────────────
        step = max(1, months // 120)
        tp   = list(range(0, months + 1, step))
        if months not in tp:
            tp.append(months)

        w_sub = wealth[:, tp]
        bands = {
            "p5":  np.percentile(w_sub, 5,  axis=0).tolist(),
            "p25": np.percentile(w_sub, 25, axis=0).tolist(),
            "p50": np.percentile(w_sub, 50, axis=0).tolist(),
            "p75": np.percentile(w_sub, 75, axis=0).tolist(),
            "p95": np.percentile(w_sub, 95, axis=0).tolist(),
            "time_years": [round(t / 12, 2) for t in tp],
        }

        # ── sample paths (100 random) ──────────────────────────────────────
        idx          = np.random.choice(num_paths, min(100, num_paths), replace=False)
        sample_paths = wealth[idx][:, tp].tolist()

        # ── histogram of final wealth ──────────────────────────────────────
        counts, edges = np.histogram(final, bins=40)
        histogram = {
            "counts":      counts.tolist(),
            "bin_centers": [round((edges[i] + edges[i + 1]) / 2) for i in range(len(counts))],
            "edges":       [round(e) for e in edges.tolist()],
        }

        # ── scalar metrics ─────────────────────────────────────────────────
        percentiles = {
            f"p{p}": int(np.percentile(final, p))
            for p in [5, 10, 25, 50, 75, 90, 95]
        }
        metrics = {
            "mean":        int(np.mean(final)),
            "std_dev":     int(np.std(final)),
            "prob_ruin":   round(float(np.mean(final == 0)) * 100, 1),
            "prob_double": round(float(np.mean(final >= self.initial_wealth * 2)) * 100, 1),
            "prob_triple": round(float(np.mean(final >= self.initial_wealth * 3)) * 100, 1),
        }

        elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)

        return {
            "percentiles":   percentiles,
            "metrics":       metrics,
            "bands":         bands,
            "sample_paths":  sample_paths,
            "histogram":     histogram,
            "time_ms":       elapsed_ms,
        }
