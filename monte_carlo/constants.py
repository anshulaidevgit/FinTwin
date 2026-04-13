import numpy as np

DEFAULT_ASSETS = {
    "stocks": {"mu": 0.10, "sigma": 0.16},
    "bonds":  {"mu": 0.04, "sigma": 0.05},
    "cash":   {"mu": 0.01, "sigma": 0.001},
}

DEFAULT_CORRELATION = np.array([
    [1.00, -0.25, 0.00],
    [-0.25, 1.00, 0.00],
    [0.00,  0.00, 1.00],
])

NUM_PATHS = 1000
TIME_STEP = 1 / 12  # monthly
