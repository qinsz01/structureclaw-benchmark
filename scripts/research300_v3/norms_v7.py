"""Printed a/b/c values retained; D.0.5 raw reduced-slenderness fallback.

The supported fixed Q235 commission uses epsilon_k=1. The input remains
lambda/epsilon_k, exactly as in norms_v6. Only an unavailable required upper
printed-table row selects D.0.5. Its lambda_n uses raw input, the explicit thickness-dependent yield strength
from GB 50017 Table 4.4.1, and math.pi;
ceil is NOT silently extended into the formula domain. No other code checks,
slenderness limits, section categories, loads, tolerances or costs change.
"""
import math
from . import norms_v6 as _printed

_TABLES = {'a': _printed.PHI_A, 'b': _printed.PHI_B, 'c': _printed.PHI_C}


def phi_d05_raw(reduced_slenderness, curve, fy=235.0):
    """D.0.5 for the existing a/b/c domain; reduced input is lambda/epsilon_k."""
    if curve not in ('a', 'b', 'c') or not math.isfinite(reduced_slenderness) or reduced_slenderness < 0:
        raise ValueError('Verified a/b/c reduced slenderness required')
    if isinstance(fy, bool) or not isinstance(fy, (int, float)) or not math.isfinite(fy) or fy <= 0:
        raise ValueError('Positive finite material yield strength fy in MPa required')
    lam_n = reduced_slenderness / math.pi * math.sqrt(fy / 206000.0)
    if curve == 'a':
        alpha1, alpha2, alpha3 = .41, .986, .152
    elif curve == 'b':
        alpha1, alpha2, alpha3 = .65, .965, .300
    else:
        alpha1 = .73
        alpha2, alpha3 = (.906, .595) if lam_n <= 1.05 else (1.216, .302)
    if lam_n <= .215:
        return 1.0 - alpha1 * lam_n * lam_n
    total = alpha2 + alpha3 * lam_n + lam_n * lam_n
    # Rationalized exact D.0.5-3 avoids subtractive cancellation.
    return 2.0 / (total + math.sqrt(total * total - 4.0 * lam_n * lam_n))


def phi_table_value(slenderness, curve, fy=235.0):
    """Delegate every original table entry/precision; formula only beyond it."""
    if curve not in ('a', 'b', 'c') or not math.isfinite(slenderness) or slenderness < 0:
        return _printed.phi_table_value(slenderness, curve)
    upper = math.ceil(slenderness - 1e-12)
    if upper < len(_TABLES[curve]):
        return _printed.phi_table_value(slenderness, curve)
    return phi_d05_raw(slenderness, curve, fy=fy)
