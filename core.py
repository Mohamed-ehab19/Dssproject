"""Calculation engine: AHP and TOPSIS written step by step with NumPy."""
import numpy as np

# Starting example only: the app lets the user rename, add and delete criteria.
CRITERIA = ["Price", "Quality", "Delivery Time", "Risk", "Expected Profit"]
UNITS = ["EGP/kg", "score /10", "hours", "% rejected or late", "thousand EGP/month"]
IS_BENEFIT = [False, True, False, False, True]

DEFAULT_COMPANY = "Nile Grill Restaurants"
DEFAULT_PROBLEM = ("Choose the best fresh chicken supplier for our restaurant branches, "
                   "balancing price, quality, delivery time, risk and expected profit.")
DEFAULT_NAMES = ["Delta Poultry", "Cairo Farms", "Al Wadi Foods", "Green Valley", "Golden Chick"]
DEFAULT_DATA = [  # Price, Quality, Time, Risk, Profit
    [98, 8.0, 24, 6, 185],
    [105, 9.0, 18, 3, 200],
    [92, 6.5, 36, 10, 170],
    [101, 8.5, 30, 4, 190],
    [95, 7.0, 12, 8, 178],
]
# Upper triangle of the criteria pairwise matrix (Saaty scale)
DEFAULT_PAIRS = {(0, 1): 1/2, (0, 2): 3, (0, 3): 1, (0, 4): 2,
                 (1, 2): 5, (1, 3): 2, (1, 4): 3,
                 (2, 3): 1/3, (2, 4): 1/2,
                 (3, 4): 2}
RANDOM_INDEX = {1: 0, 2: 0, 3: 0.58, 4: 0.90, 5: 1.12, 6: 1.24, 7: 1.32, 8: 1.41, 9: 1.45, 10: 1.49}


def pairwise_matrix(n, upper):
    """Full reciprocal matrix from its upper triangle."""
    a = np.ones((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            a[i, j] = upper.get((i, j), 1.0)
            a[j, i] = 1.0 / a[i, j]
    return a


def ahp_priorities(a):
    """Priority vector (average of normalised columns) + consistency check."""
    a = np.asarray(a, float)
    n = len(a)
    col_sum = a.sum(axis=0)
    normalized = a / col_sum
    w = normalized.mean(axis=1)
    weighted_sum = a @ w
    lambdas = weighted_sum / w
    lambda_max = lambdas.mean()
    ci = (lambda_max - n) / (n - 1) if n > 1 else 0.0
    ci = 0.0 if abs(ci) < 1e-9 else ci
    ri = RANDOM_INDEX[n]
    cr = ci / ri if ri else 0.0
    return dict(matrix=a, col_sum=col_sum, normalized=normalized, weights=w,
                weighted_sum=weighted_sum, lambdas=lambdas,
                lambda_max=lambda_max, ci=ci, ri=ri, cr=cr)


def eigen_weights(a):
    """Exact principal-eigenvector weights (used only to verify the approximation)."""
    values, vectors = np.linalg.eig(np.asarray(a, float))
    v = np.abs(vectors[:, np.argmax(values.real)].real)
    return v / v.sum()


def ratio_matrix(column, benefit):
    """Alternative pairwise matrix built from measured data.
    Benefit: a_ij = x_i / x_j.  Cost: a_ij = x_j / x_i."""
    x = np.asarray(column, float)
    if not benefit:
        x = 1.0 / x
    return x[:, None] / x[None, :]


def check_weights(weights):
    """Weights must be non-negative and add up to exactly 1."""
    w = np.asarray(weights, float)
    if (w < 0).any() or abs(w.sum() - 1) > 1e-6:
        raise ValueError(f"Weights must add up to 1, got {w.sum():.6f}")
    return w


def ahp(data, criteria_matrix, benefit, manual=None, weights=None):
    """manual  = {criterion index: pairwise matrix of alternatives} overrides the data ratios.
    weights = criteria weights typed by the user; replaces the pairwise weights."""
    data = np.asarray(data, float)
    manual = manual or {}
    crit = ahp_priorities(criteria_matrix)
    alt = [ahp_priorities(manual[j] if j in manual else ratio_matrix(data[:, j], benefit[j]))
           for j in range(data.shape[1])]
    local = np.column_stack([r["weights"] for r in alt])
    w = crit["weights"] if weights is None else check_weights(weights)
    scores = local @ w
    return dict(criteria=crit, weights=w, alternatives=alt, local=local,
                contribution=local * w, scores=scores, rank=ranking(scores))


def topsis(data, weights, benefit):
    x = np.asarray(data, float)
    w = check_weights(weights)
    norms = np.sqrt((x ** 2).sum(axis=0))
    r = x / norms
    v = r * w
    benefit = np.array(benefit, bool)
    best = np.where(benefit, v.max(axis=0), v.min(axis=0))
    worst = np.where(benefit, v.min(axis=0), v.max(axis=0))
    d_best = np.sqrt(((v - best) ** 2).sum(axis=1))
    d_worst = np.sqrt(((v - worst) ** 2).sum(axis=1))
    total = d_best + d_worst
    closeness = np.divide(d_worst, total, out=np.full_like(total, 0.5), where=total > 0)
    return dict(weights=w, norms=norms, normalized=r, weighted=v, best=best, worst=worst,
                d_best=d_best, d_worst=d_worst, scores=closeness, rank=ranking(closeness))


def topsis_pymcdm(data, weights, benefit):
    """Same problem solved by the PyMCDM library, for verification."""
    from pymcdm.methods import TOPSIS
    from pymcdm.normalizations import vector_normalization
    types = np.where(np.array(benefit, bool), 1, -1)
    return TOPSIS(normalization_function=vector_normalization)(np.asarray(data, float), check_weights(weights), types)


def ranking(scores):
    """1 = best; equal scores share a rank."""
    s = np.round(np.asarray(scores, float), 10)
    return np.array([1 + int((s > v).sum()) for v in s])
