#!/usr/bin/env python3
"""
Exact zero-float rational interval arithmetic library and Layer-1 verifier for:
  Theorem (C_70a): Milman's Reverse Brunn-Minkowski constant satisfies
    C_70a > 120280 / 100000 = 1.20280  (in fact > 1.202800...).

Uses ONLY Python standard library (`fractions.Fraction`, `math.isqrt`, `json`, `hashlib`).
ZERO floating-point operations anywhere on any decision path.
"""

from __future__ import annotations
import hashlib
import json
import math
import os
import sys
from fractions import Fraction
from typing import Tuple

Interval = Tuple[Fraction, Fraction]


# ==============================================================================
# 1. EXACT RATIONAL INTERVAL ARITHMETIC PRIMITIVES (ZERO FLOATS!)
# ==============================================================================

def iv_add(a: Interval, b: Interval) -> Interval:
    return (a[0] + b[0], a[1] + b[1])


def iv_sub(a: Interval, b: Interval) -> Interval:
    return (a[0] - b[1], a[1] - b[0])


def iv_mul_pos(a: Interval, b: Interval) -> Interval:
    assert a[0] >= 0 and b[0] >= 0
    return (a[0] * b[0], a[1] * b[1])


def iv_div_pos(a: Interval, b: Interval) -> Interval:
    assert a[0] >= 0 and b[0] > 0
    return (a[0] / b[1], a[1] / b[0])


def isqrt_frac_iv(q: Fraction, prec_bits: int = 80) -> Interval:
    """Exact two-sided rational bracket [lo, hi] for sqrt(q) with lo^2 <= q <= hi^2."""
    assert q >= 0
    if q == 0:
        return (Fraction(0), Fraction(0))
    scale = 1 << prec_bits
    # Multiply q by scale^2 = (num * scale^2) // den
    num = q.numerator * (scale * scale)
    den = q.denominator
    f = num // den
    s_lo = math.isqrt(f)
    # Check exactness: (s_lo / scale)^2 <= q
    lo = Fraction(s_lo, scale)
    # Ceiling: if s_lo^2 * den == num and num % den == 0, exact; else s_lo + 1
    if (s_lo * s_lo) * den == num:
        hi = lo
    else:
        hi = Fraction(s_lo + 1, scale)
    assert lo * lo <= q <= hi * hi
    return (lo, hi)


def simplify_iv(iv: Interval, bits: int = 96) -> Interval:
    """Outward-round an interval [lo, hi] to dyadic denominators 2^bits to prevent fraction blowup."""
    lo, hi = iv
    scale = 1 << bits
    # floor(lo * scale) / scale <= lo, ceil(hi * scale) / scale >= hi
    n_lo = (lo.numerator * scale) // lo.denominator
    n_hi = -((-hi.numerator * scale) // hi.denominator)
    out = (Fraction(n_lo, scale), Fraction(n_hi, scale))
    assert out[0] <= lo and hi <= out[1]
    return out


def atan_recip_iv(m: int, terms: int = 24) -> Interval:
    """Exact bracket for arctan(1/m) (m >= 2 integer) via alternating Gregory series."""
    assert m >= 2
    s = Fraction(0)
    m2 = m * m
    p = m
    for k in range(terms):
        term = Fraction(1, (2 * k + 1) * p)
        if k % 2 == 0:
            s += term
        else:
            s -= term
        p *= m2
    nxt = Fraction(1, (2 * terms + 1) * p)
    if terms % 2 == 0:
        return (s, s + nxt)
    else:
        return (s - nxt, s)


def pi_iv(terms: int = 22) -> Interval:
    """Exact bracket for pi via Machin's formula: pi = 16*atan(1/5) - 4*atan(1/239)."""
    a5 = atan_recip_iv(5, terms)
    a239 = atan_recip_iv(239, max(6, terms // 3))
    lo = 16 * a5[0] - 4 * a239[1]
    hi = 16 * a5[1] - 4 * a239[0]
    return simplify_iv((lo, hi), 100)


_PI_IV = pi_iv(24)
_SQRT_PI_IV = (isqrt_frac_iv(_PI_IV[0], 90)[0], isqrt_frac_iv(_PI_IV[1], 90)[1])
_SQRT2_IV = isqrt_frac_iv(Fraction(2), 90)


def ln_iv(x: Fraction, terms: int = 26) -> Interval:
    """
    Exact two-sided rational bracket for ln(x) (x > 0) via binary reduction x = 2^p * r,
    r in [1, 2), and atanh series y = (r-1)/(r+1) in [0, 1/3] with exact geometric tail.
    """
    assert x > 0
    # Compute ln(2) bracket via y = (2-1)/(2+1) = 1/3:
    def _atanh_pos(y: Fraction, T: int) -> Interval:
        assert Fraction(0) <= y < Fraction(1)
        if y == 0:
            return (Fraction(0), Fraction(0))
        y2 = y * y
        pw = y
        s = Fraction(0)
        for k in range(T):
            s += pw / (2 * k + 1)
            pw *= y2
        # Exact geometric remainder: sum_{k=T}^inf y^{2k+1}/(2k+1) <= y^{2T+1} / ((2T+1)*(1 - y^2))
        rem = pw / ((2 * T + 1) * (1 - y2))
        return (2 * s, 2 * (s + rem))

    # Binary reduction: find integer p such that 1 <= x * 2^{-p} < 2
    # Use bit_length on integer floor/ceil
    p = x.numerator.bit_length() - x.denominator.bit_length()
    r = x * Fraction(1, 1 << p) if p >= 0 else x * Fraction(1 << (-p), 1)
    while r >= 2:
        r /= 2
        p += 1
    while r < 1:
        r *= 2
        p -= 1
    assert Fraction(1) <= r < Fraction(2)

    y = (r - 1) / (r + 1)
    ln_r = _atanh_pos(y, terms)
    if p == 0:
        return simplify_iv(ln_r, 96)
    ln2 = _atanh_pos(Fraction(1, 3), terms + 4)
    if p > 0:
        out = (ln_r[0] + p * ln2[0], ln_r[1] + p * ln2[1])
    else:
        out = (ln_r[0] + p * ln2[1], ln_r[1] + p * ln2[0])
    return simplify_iv(out, 96)


def exp_iv(x: Fraction, terms: int = 24) -> Interval:
    """
    Exact two-sided rational bracket for exp(x) for any rational x.
    Uses range reduction exp(x) = (exp(x / m))^m with |x / m| <= 1/2.
    """
    if x == 0:
        return (Fraction(1), Fraction(1))
    if x < 0:
        lo_pos, hi_pos = exp_iv(-x, terms)
        assert lo_pos > 0
        return simplify_iv((Fraction(1) / hi_pos, Fraction(1) / lo_pos), 96)
    # x > 0: choose integer m >= 1 so z = x / m <= 1/2
    m = int(x * 2) + 1
    z = x / m
    assert Fraction(0) < z <= Fraction(1, 2)
    s = Fraction(0)
    term = Fraction(1)
    for k in range(terms):
        s += term
        term = term * z / (k + 1)
    # Remainder sum_{k=terms}^inf z^k / k! <= term / (1 - z/(terms+1)) <= term * (terms+1)/(terms)
    # Since z <= 1/2 and terms >= 10, z/(terms+1) <= 1/(2*(terms+1)), exact geometric bound:
    rem = term * Fraction(terms + 1, terms + 1 - z)
    base_lo, base_hi = simplify_iv((s, s + rem), 100)
    # Integer power by squaring with outward simplification
    def pow_iv(iv: Interval, e: int) -> Interval:
        res = (Fraction(1), Fraction(1))
        cur = iv
        while e > 0:
            if e & 1:
                res = simplify_iv((res[0] * cur[0], res[1] * cur[1]), 100)
            e >>= 1
            if e > 0:
                cur = simplify_iv((cur[0] * cur[0], cur[1] * cur[1]), 100)
        return res
    return pow_iv((base_lo, base_hi), m)


def erfc_iv(x: Fraction) -> Interval:
    """
    Exact two-sided rational bracket for erfc(x) for x >= 0.
    - For x <= 5/2: exact alternating Maclaurin series for erf(x), terms strictly decrease once k >= x^2.
    - For x > 5/2: exact alternating asymptotic expansion of erfc(x) via repeated integration by parts:
        int_x^inf e^{-t^2} dt = (e^{-x^2}/(2x)) * sum_{k=0}^{M-1} (-1)^k (2k-1)!! / (2x^2)^k + R_M,
      where R_M = (-1)^M ((2M-1)!! / 2^M) int_x^inf e^{-t^2} t^{-2M} dt has sign (-1)^M and
      |R_M| <= next term (by bounding t^{-2M} <= x^{-2M} -> Wait: actually by one more IBP,
      R_M has sign (-1)^M and R_M + R_{M+1} = term_M => 0 <= (-1)^M R_M <= |term_M|!).
    """
    assert x >= 0
    if x == 0:
        return (Fraction(1), Fraction(1))
    if x <= Fraction(5, 2):
        # Alternating Maclaurin series: erf(x) = (2/sqrt(pi)) * sum_{k=0}^inf (-1)^k x^{2k+1} / (k! (2k+1))
        # Choose T even > x^2 + 30 so terms strictly decrease and tail < 1e-20
        T = 44  # even: partial sum S_{T-1} (up to k=T-1, odd) is a LOWER bound, S_T (up to k=T, even) is UPPER bound!
        x2 = x * x
        s = Fraction(0)
        pw = x  # x^{2k+1} / k!
        s_prev = Fraction(0)
        for k in range(T + 1):
            term = pw / (2 * k + 1)
            s_prev = s
            if k % 2 == 0:
                s += term
            else:
                s -= term
            if k < T:
                pw = pw * x2 / (k + 1)
        # Verify strictly decreasing at k = T: x^2 / T < 1
        assert x2 < T
        # Since T is even, last term added was positive -> s_prev < exact < s
        sum_lo, sum_hi = s_prev, s
        erf_lo = (2 * sum_lo) / _SQRT_PI_IV[1]
        erf_hi = (2 * sum_hi) / _SQRT_PI_IV[0]
        erfc_lo = max(Fraction(0), 1 - erf_hi)
        erfc_hi = 1 - erf_lo
        assert erfc_lo > 0
        return simplify_iv((erfc_lo, erfc_hi), 96)
    else:
        # Exact IBP alternating asymptotic expansion for x > 5/2:
        #   erfc(x) = (e^{-x^2} / (sqrt(pi) * x)) * [ sum_{k=0}^{M-1} (-1)^k (2k-1)!! / (2x^2)^k + R_M ]
        # Optimal truncation M = floor(x^2) (so terms decrease up to k = M).
        # Even M: R_M > 0, so S_{M-1} < exact < S_M!
        # Let's pick M even <= int(2 * x * x) // 2:
        M = max(4, min(14, (int(x * x) // 2) * 2))
        two_x2 = 2 * x * x
        s = Fraction(0)
        term = Fraction(1)  # k=0 term
        s_prev = Fraction(0)
        for k in range(M + 1):
            s_prev = s
            if k % 2 == 0:
                s += term
            else:
                s -= term
            term = term * (2 * k + 1) / two_x2
        # M is even -> last added term (k=M) is positive -> exact is between s_prev (M terms, k=0..M-1) and s (k=0..M)!
        # Verify strict bracketing (k=M-1 odd -> remainder > 0, k=M even -> remainder < 0):
        assert s_prev < s
        exp_neg = exp_iv(-x * x, 26)
        pref_lo = exp_neg[0] / (_SQRT_PI_IV[1] * x)
        pref_hi = exp_neg[1] / (_SQRT_PI_IV[0] * x)
        return simplify_iv((pref_lo * s_prev, pref_hi * s), 96)


def taup_iv(g: Fraction) -> Interval:
    """
    Exact two-sided rational bracket for tau'(g / sqrt(2*pi)) = 2 * exp(-g^2 / 2) / erfc(g / sqrt(2))
    for g >= 0.
    Uses monotonicity of erfc(x) (strictly decreasing in x) with x = g / sqrt(2) in [g / sqrt2_hi, g / sqrt2_lo].
    """
    assert g >= 0
    if g == 0:
        return (Fraction(2), Fraction(2))
    x_lo = g / _SQRT2_IV[1]
    x_hi = g / _SQRT2_IV[0]
    # Since erfc is strictly decreasing: erfc(x_hi) <= erfc(g/sqrt(2)) <= erfc(x_lo)
    erfc_lo = erfc_iv(x_hi)[0]
    erfc_hi = erfc_iv(x_lo)[1]
    e_iv = exp_iv(-g * g / 2, 24)
    return simplify_iv((2 * e_iv[0] / erfc_hi, 2 * e_iv[1] / erfc_lo), 92)


def h_r_g_iv(r_iv: Interval, g: Fraction, c0: Fraction) -> Interval:
    """Exact bracket for h_r(g) = c0 / (sqrt(r) * tau'(g/sqrt(2*pi)) + c0) for all r in r_iv."""
    sr_lo = isqrt_frac_iv(r_iv[0], 72)[0]
    sr_hi = isqrt_frac_iv(r_iv[1], 72)[1]
    tp = taup_iv(g)
    denom_lo = sr_lo * tp[0] + c0
    denom_hi = sr_hi * tp[1] + c0
    return simplify_iv((c0 / denom_hi, c0 / denom_lo), 90)


# ==============================================================================
# 2. COMPLETE LAYER-1 CERTIFICATE VERIFIER (ZERO FLOATS ON ANY DECISION PATH!)
# ==============================================================================

def parse_exact_fraction(val, name: str) -> Fraction:
    """Strict JSON schema parser: ONLY string rationals 'p/q' or exact integers; rejects floats/bools."""
    if isinstance(val, bool) or isinstance(val, float):
        raise ValueError(f"Schema violation for {name}: float/bool forbidden ({val!r})")
    if isinstance(val, int):
        return Fraction(val)
    if isinstance(val, str):
        if "." in val or "e" in val or "E" in val:
            raise ValueError(f"Schema violation for {name}: decimal/scientific notation forbidden ({val!r})")
        return Fraction(val)
    raise ValueError(f"Schema violation for {name}: unsupported type {type(val)}")


def verify_certificate(cert_path: str, verbose: bool = True) -> dict:
    raw = open(cert_path, "rb").read()
    sha256 = hashlib.sha256(raw).hexdigest()
    cert = json.loads(raw.decode("utf-8"))

    # Strict schema checks
    n = cert["n"]
    j = cert["j"]
    if not (isinstance(n, int) and isinstance(j, int) and not isinstance(n, bool) and not isinstance(j, bool)):
        raise ValueError("n and j must be exact integers")
    if not (n >= 100 and 1 <= j < n):
        raise ValueError("Invalid (n, j)")
    k = n - j
    theta = Fraction(j, n)
    lam = Fraction(k, j)

    r_low = parse_exact_fraction(cert["r_low"], "r_low")
    c0 = parse_exact_fraction(cert["c0"], "c0")
    s_slope = parse_exact_fraction(cert["s_slope"], "s_slope")
    delta = parse_exact_fraction(cert["delta"], "delta")
    c_star_cert = parse_exact_fraction(cert["c_star_lb"], "c_star_lb")
    off_cert = parse_exact_fraction(cert["off_ub"], "off_ub")
    K_th_cert = parse_exact_fraction(cert["K_th_lb"], "K_th_lb")
    K_delta_cert = parse_exact_fraction(cert["K_delta_ub"], "K_delta_ub")
    K_pert_cert = parse_exact_fraction(cert["K_pert_ub"], "K_pert_ub")
    G_target = parse_exact_fraction(cert["G_target"], "G_target")
    C70_target = parse_exact_fraction(cert["C70_target"], "C70_target")

    assert Fraction(0) < r_low < Fraction(1)
    assert c0 > 0 and s_slope > 0 and delta > 0
    assert c_star_cert > 0 and K_th_cert > 0 and K_delta_cert > 0 and K_pert_cert > 0 and G_target > 0

    # --- CHECK 1: Exact finite-n Robbins lower bound on (1/n) log T_0(n, j) ---
    # log T_0 = (1 + theta)*log(n!) - 2*log(j!) - log(k!) + k*log(1-theta) + (3/2)*j*log(theta)
    # Robbins: log(m!) in [0.5*log(2*pi*m) + m*log(m) - m + 1/(12m+1),  ... + 1/(12m)]
    def log_fact_iv(m: int) -> Interval:
        l_2pim = (ln_iv(Fraction(2 * m) * _PI_IV[0])[0], ln_iv(Fraction(2 * m) * _PI_IV[1])[1])
        lm = ln_iv(Fraction(m))
        lo = Fraction(1, 2) * l_2pim[0] + m * lm[0] - m + Fraction(1, 12 * m + 1)
        hi = Fraction(1, 2) * l_2pim[1] + m * lm[1] - m + Fraction(1, 12 * m)
        return (lo, hi)

    lfn = log_fact_iv(n)
    lfj = log_fact_iv(j)
    lfk = log_fact_iv(k)
    l_th = ln_iv(theta)
    l_1mth = ln_iv(1 - theta)
    log_T0_lo = ((1 + theta) * lfn[0] - 2 * lfj[1] - lfk[1]
                 + k * l_1mth[0] + Fraction(3, 2) * j * l_th[0]) / n

    # --- CHECK 2: Exact finite-n hypergeometric A_{n,j} < 0 and B_{n,j} ---
    p1 = Fraction(j, n)
    p2 = Fraction(j * (j - 1), n * (n - 1))
    p3 = p2 * Fraction(j - 2, n - 2)
    p4 = p3 * Fraction(j - 3, n - 3)
    A_nj = p1 - 7 * p2 + 12 * p3 - 6 * p4
    B_nj = 3 * p2 - 6 * p3 + 3 * p4
    if not (A_nj < 0):
        raise AssertionError(f"Hypergeometric A_{{n,j}} must be < 0, got {float(A_nj)}")

    # --- CHECK 3: Exact K_th_lb <= (-ln(theta) - (1 - theta)) / (1 - theta)^2 ---
    # Exact theorem: (p ln(p/theta) - (p-theta))/(p-theta)^2 is strictly decreasing on [0, 1],
    # so its minimum on [0, 1] is attained at p = 1: (-ln(theta) - (1-theta))/(1-theta)^2.
    K_th_exact_lo = (-l_th[1] - (1 - theta)) / ((1 - theta) ** 2)
    if not (K_th_cert <= K_th_exact_lo):
        raise AssertionError(f"K_th_lb failed: {float(K_th_cert)} > {float(K_th_exact_lo)}")

    # --- CHECK 4: Exact continuum certification of K_delta_ub ---
    # Suffices to prove K_delta_ub*(1-t)^2 + (1+delta)*t^4 - 1 >= 0 for ALL t in [0, 1].
    # Write P(t) = (1+delta)*t^4 + K*t^2 - 2*K*t + (K - 1).
    # Note P''(t) = 12*(1+delta)*t^2 + 2*K > 0 everywhere (strictly convex on R!).
    # Partition [0, 1] into M_t intervals; on [a, b], by convexity/monotonicity of terms:
    #   P(t) >= (1+delta)*a^4 + K*a^2 - 2*K*b + (K - 1)  OR better: tangent line / exact interval!
    # Even simpler and sharper: P'(t) = 4*(1+delta)*t^3 + 2*K*(t - 1) is strictly increasing!
    # Find unique bracket [t_lo, t_hi] where P'(t_lo) <= 0 <= P'(t_hi); then for ALL t in R:
    #   P(t) >= P(t_lo) + P'(t_lo)*(t_hi - t_lo)  (since P is convex and min lies in [t_lo, t_hi]!!)!
    def P_val(t: Fraction) -> Fraction:
        return (1 + delta) * (t ** 4) + K_delta_cert * ((1 - t) ** 2) - 1

    def P_der(t: Fraction) -> Fraction:
        return 4 * (1 + delta) * (t ** 3) - 2 * K_delta_cert * (1 - t)

    t_lo, t_hi = Fraction(0), Fraction(1)
    assert P_der(t_lo) < 0 and P_der(t_hi) > 0
    for _ in range(50):
        tm = (t_lo + t_hi) / 2
        if P_der(tm) <= 0:
            t_lo = tm
        else:
            t_hi = tm
    # By convexity of P (P'' > 0 everywhere), for ANY t in R:
    #   P(t) >= P(t_lo) + P'(t_lo) * (t - t_lo)  [valid for t >= t_lo, and since min t* in [t_lo, t_hi],
    #   P(t*) >= P(t_lo) + P'(t_lo) * (t_hi - t_lo) since P'(t_lo) <= 0 and t* - t_lo <= t_hi - t_lo!]
    P_min_lb = P_val(t_lo) + P_der(t_lo) * (t_hi - t_lo)
    if not (P_min_lb >= 0):
        raise AssertionError(f"K_delta_ub failed: P_min_lb = {float(P_min_lb)} < 0")

    # --- CHECK 5: Exact continuum certification of off_ub for ALL p in [0, 1] ---
    # 3 pieces:
    #   (a) [theta, 1]: g(p) - s*d(p) <= (1 - s*K_th/2)*(p - theta)^2 <= 0 (verify s*K_th_cert >= 2!)
    if not (s_slope * K_th_cert >= 2):
        raise AssertionError("Need s_slope * K_th_cert >= 2 to cover [theta, 1]")
    #   (b) [0, r_low*theta]: d(p) is strictly decreasing on [0, theta], so d(p) >= d(r_low*theta).
    #       g(p) = (p-theta)^2 + 2p(1-p) = -p^2 + 2(1-theta)p + theta^2 is strictly increasing on [0, 1-theta] (and r_low*theta < 1-theta),
    #       so max on [0, r_low*theta] is g(r_low*theta). Verify g(r_low*theta) - s*d(r_low*theta) <= off_cert!
    p_cut = r_low * theta
    assert p_cut <= 1 - theta
    d_cut_lo = Fraction(1, 2) * (p_cut * ln_iv(r_low)[0] - (p_cut - theta))
    g_cut = (p_cut - theta) ** 2 + 2 * p_cut * (1 - p_cut)
    if not (g_cut - s_slope * d_cut_lo <= off_cert):
        raise AssertionError(f"off_ub failed on [0, r_low*theta]: {float(g_cut - s_slope * d_cut_lo)} > {float(off_cert)}")
    #   (c) [r_low*theta, theta]: g(p) = (p-theta)^2 + 2p(1-p)(1 - p/theta).
    #       Subdivide into M_p = 240 intervals [pa, pb]:
    #         - d(p) is strictly decreasing on [0, theta] => d(p) >= d(pb) on [pa, pb]!
    #         - g(p): term1 (p-theta)^2 <= (pa - theta)^2; term2 = 2p(1-p)(1-p/theta) <= 2 * max_on_[pa,pb](p(1-p)) * (1 - pa/theta)
    #           (since 1-p/theta decreasing and p(1-p) increasing on [0, 1/2], and theta < 1/2 => p(1-p) <= pb*(1-pb)!!).
    assert theta <= Fraction(1, 2)
    M_p = 480
    for idx in range(M_p):
        pa = p_cut + (theta - p_cut) * Fraction(idx, M_p)
        pb = p_cut + (theta - p_cut) * Fraction(idx + 1, M_p)
        g_hi = (pa - theta) ** 2 + 2 * pb * (1 - pb) * (1 - pa / theta)
        if idx + 1 == M_p:
            d_lo = Fraction(0)
        else:
            d_lo = Fraction(1, 2) * (pb * ln_iv(pb / theta)[0] - (pb - theta))
        if not (g_hi - s_slope * d_lo <= off_cert):
            raise AssertionError(f"off_ub failed on subinterval {idx}: {float(g_hi - s_slope*d_lo)} > {float(off_cert)}")

    # --- CHECK 6: Exact continuum certification of K_pert_ub for ALL u in R ---
    # Certify min(1, theta * (1 - e^{-u})^2) <= K_pert_ub * phi_lam(u) for ALL u in (-inf, +inf):
    def phi_lam_iv(u: Fraction) -> Interval:
        eu = exp_iv(u, 22)
        num_lo = 1 + lam * eu[0]
        num_hi = 1 + lam * eu[1]
        l_num = (ln_iv(num_lo)[0], ln_iv(num_hi)[1])
        l_den = ln_iv(1 + lam)
        lin = (lam / (1 + lam)) * u
        return (l_num[0] - l_den[1] - lin, l_num[1] - l_den[0] - lin)

    # Zone A: u <= -2 (phi_lam decreasing on (-inf, 0], verify K_pert * phi_lam(-2) >= 1)
    if not (K_pert_cert * phi_lam_iv(Fraction(-2))[0] >= 1):
        raise AssertionError("K_pert_ub failed for u <= -2")
    # Zone B: u >= 2 (phi_lam increasing on [0, inf), theta*(1-e^{-u})^2 <= theta, verify K_pert * phi_lam(2) >= theta)
    if not (K_pert_cert * phi_lam_iv(Fraction(2))[0] >= theta):
        raise AssertionError("K_pert_ub failed for u >= 2")
    # Zone C: u in [-eps_u, eps_u] with eps_u = 1/4:
    #   phi_lam''(u) = lam*e^u / (1 + lam*e^u)^2. Since lam*e^u > 0, x/(1+x)^2 is unimodal (max at x=1),
    #   so min on [-eps_u, eps_u] is attained at an endpoint -eps_u or +eps_u!
    eps_u = Fraction(1, 4)
    eu_m = exp_iv(-eps_u, 20)
    eu_p = exp_iv(eps_u, 20)
    d2_m_lo = (lam * eu_m[0]) / ((1 + lam * eu_m[1]) ** 2)
    d2_p_lo = (lam * eu_p[0]) / ((1 + lam * eu_p[1]) ** 2)
    m2_lo = min(d2_m_lo, d2_p_lo)
    # On [-eps_u, eps_u], |1 - e^{-u}| <= e^{eps_u} |u| => theta*(1-e^{-u})^2 <= theta * e^{2*eps_u} * u^2,
    # while phi_lam(u) >= (1/2) * m2_lo * u^2. Check theta * e^{2*eps_u} <= K_pert_cert * (1/2) * m2_lo!
    e2eps_hi = exp_iv(2 * eps_u, 20)[1]
    if not (theta * e2eps_hi <= K_pert_cert * Fraction(1, 2) * m2_lo):
        raise AssertionError("K_pert_ub failed on [-1/4, 1/4]")
    # Zone D1: [-2, -1/4], M_u = 140 subintervals [ua, ub] (phi_lam decreasing => min at ub; (1-e^{-u})^2 decreasing => max at ua)
    M_u = 350
    for idx in range(M_u):
        ua = Fraction(-2) + Fraction(7, 4) * Fraction(idx, M_u)
        ub = Fraction(-2) + Fraction(7, 4) * Fraction(idx + 1, M_u)
        # On [ua, ub] subset (-inf, 0]: e^{-u} >= 1, so (1 - e^{-u})^2 = (e^{-u} - 1)^2 <= (e^{-ua} - 1)^2
        em_ua_hi = exp_iv(-ua, 20)[1]
        num_hi = min(Fraction(1), theta * ((em_ua_hi - 1) ** 2))
        den_lo = phi_lam_iv(ub)[0]
        if not (num_hi <= K_pert_cert * den_lo):
            raise AssertionError(f"K_pert_ub failed on negative subinterval {idx}: {float(num_hi/den_lo)} > {float(K_pert_cert)}")
    # Zone D2: [1/4, 2], M_u = 140 subintervals [ua, ub] (phi_lam increasing => min at ua; (1-e^{-u})^2 increasing => max at ub)
    for idx in range(M_u):
        ua = Fraction(1, 4) + Fraction(7, 4) * Fraction(idx, M_u)
        ub = Fraction(1, 4) + Fraction(7, 4) * Fraction(idx + 1, M_u)
        em_ub_lo = exp_iv(-ub, 20)[0]
        num_hi = min(Fraction(1), theta * ((1 - em_ub_lo) ** 2))
        den_lo = phi_lam_iv(ua)[0]
        if not (num_hi <= K_pert_cert * den_lo):
            raise AssertionError(f"K_pert_ub failed on positive subinterval {idx}: {float(num_hi/den_lo)} > {float(K_pert_cert)}")

    # --- CHECK 7: Exact continuum certification of c_star_lb for ALL r in [r_low, 1/theta] ---
    # Exact closed-form integral of weight: int_{ga}^{gb} (1 - g^2) e^{-g^2/2} dg = gb*e^{-gb^2/2} - ga*e^{-ga^2/2}!
    # Prefactor of -gamma_2(r, c0): 1 / sqrt(2) * (2 / sqrt(2*pi)) = 1 / sqrt(pi)!
    # Wait: DOUBLE CHECK PREFACTOR!!
    #   gamma_2(r) = (1/sqrt(2)) * E_G[ h_r(G) * (G^2 - 1) ]
    #   -gamma_2(r) = (1/sqrt(2)) * int_{-inf}^{inf} (1/sqrt(2*pi)) e^{-g^2/2} h_r(g) (1 - g^2) dg
    #               = (1/sqrt(2)) * (2/sqrt(2*pi)) * int_0^inf e^{-g^2/2} h_r(g) (1 - g^2) dg
    #               = (1/sqrt(pi)) * int_0^inf e^{-g^2/2} h_r(g) (1 - g^2) dg !!
    #   CHECK: (1/sqrt(2)) * (2/sqrt(2*pi)) = 2 / (2 * sqrt(pi)) = 1 / sqrt(pi)!! EXACT!!
    # Precompute grid points g_m in [0, G_max] with exact node at g = 1!
    G_max = Fraction(7)
    # 160 subintervals on [0, 1] (step 1/160) + 300 subintervals on [1, 7] (step 1/50)
    g_nodes = [Fraction(i, 160) for i in range(161)] + [Fraction(1) + Fraction(i, 50) for i in range(1, 301)]
    # Precompute exp(-g^2 / 2) and tau'(g/sqrt(2pi)) at all g_nodes ONCE!
    g_exp = [exp_iv(-g * g / 2, 22) for g in g_nodes]
    g_taup = [taup_iv(g) for g in g_nodes]
    # Precompute exact signed interval weights W_m = g_{m+1} e^{-g_{m+1}^2/2} - g_m e^{-g_m^2/2}:
    #   On [0, 1]: g e^{-g^2/2} is strictly INCREASING -> W_m > 0; need lower bound W_m_lo >= 0!
    #   On [1, 7]: g e^{-g^2/2} is strictly DECREASING -> W_m < 0; |W_m| = g_m e^{-g_m^2/2} - g_{m+1} e^{-g_{m+1}^2/2} > 0; need UPPER bound |W_m|_hi!
    pos_weights_lo = []
    neg_weights_hi = []
    for m in range(len(g_nodes) - 1):
        ga, gb = g_nodes[m], g_nodes[m + 1]
        if gb <= 1:
            w_lo = gb * g_exp[m + 1][0] - ga * g_exp[m][1]
            assert w_lo >= 0
            pos_weights_lo.append((m + 1, w_lo))  # use right endpoint g_{m+1} for h_lo
        else:
            assert ga >= 1
            w_abs_hi = ga * g_exp[m][1] - gb * g_exp[m + 1][0]
            assert w_abs_hi >= 0
            neg_weights_hi.append((m, w_abs_hi))  # use left endpoint g_m for h_hi
    # Tail [G_max, inf): int_{G_max}^inf (g^2 - 1) e^{-g^2/2} dg = G_max * e^{-G_max^2 / 2}
    tail_abs_hi = G_max * g_exp[-1][1]

    # Partition r in [r_low, 1/theta] into M_r = 400 subintervals!
    r_max = Fraction(1) / theta
    M_r = 400
    min_neg_g2_lo = None
    for ri in range(M_r):
        ra = r_low + (r_max - r_low) * Fraction(ri, M_r)
        rb = r_low + (r_max - r_low) * Fraction(ri + 1, M_r)
        sra_lo = isqrt_frac_iv(ra, 72)[0]
        srb_hi = isqrt_frac_iv(rb, 72)[1]
        # Integral lower bound valid for ALL r in [ra, rb]:
        pos_sum = Fraction(0)
        for idx_g, w_lo in pos_weights_lo:
            # h_r(g) >= c0 / (srb_hi * taup_hi + c0)
            h_lo = c0 / (srb_hi * g_taup[idx_g][1] + c0)
            pos_sum += w_lo * h_lo
        neg_sum = Fraction(0)
        for idx_g, w_abs_hi in neg_weights_hi:
            # h_r(g) <= c0 / (sra_lo * taup_lo + c0)
            h_hi = c0 / (sra_lo * g_taup[idx_g][0] + c0)
            neg_sum += w_abs_hi * h_hi
        # Tail: h_r(g) <= h_ra(G_max)
        h_tail_hi = c0 / (sra_lo * g_taup[-1][0] + c0)
        neg_sum += tail_abs_hi * h_tail_hi
        int_lo = pos_sum - neg_sum
        assert int_lo > 0
        neg_g2_lo = int_lo / _SQRT_PI_IV[1]
        if min_neg_g2_lo is None or neg_g2_lo < min_neg_g2_lo:
            min_neg_g2_lo = neg_g2_lo

    c_star_exact_lo = Fraction(8, 3) * (min_neg_g2_lo ** 2)
    if not (c_star_cert <= c_star_exact_lo):
        raise AssertionError(f"c_star_lb failed: {float(c_star_cert)} > {float(c_star_exact_lo)}")

    # --- CHECK 8: Exact Completed-Square 3-Jaw Vise Proof (ZERO GRIDS, ZERO FLOATS!) ---
    # 8a. Verify c_star_cert * s_slope < 1
    assert c_star_cert * s_slope < 1
    # 8b. Exact upper bound on D1_max = G_target + ln(n + 1) / n
    ln_np1_hi = ln_iv(Fraction(n + 1))[1]
    D1_max = G_target + ln_np1_hi / n
    r2_max = 2 * K_pert_cert * D1_max
    # 8c. Compute exact rational constants in Q(x, t) = C_xx*x^2 - C_xt*x*t + C_tt_pos*t^2 + C_0:
    v_c = Fraction(j * k, n * (n - 1))
    M_coeff = ((1 + delta) / (theta * theta)) * B_nj
    R_const = theta * (1 - theta) - off_cert
    C_xx = (1 - c_star_cert * s_slope) - c_star_cert * M_coeff * (2 / (K_th_cert * v_c))
    assert C_xx > 0, f"C_xx must be > 0, got {float(C_xx)}"
    # Note C_xt^2 = (2 * c_star * M_coeff / v_c)^2 * (2 / K_th) * r2_max  (EXACT RATIONAL — NO SQRT NEEDED!!)
    C_xt_sq = ((2 * c_star_cert * M_coeff / v_c) ** 2) * (Fraction(2) / K_th_cert) * r2_max
    C_tt_pos = c_star_cert * (K_delta_cert * r2_max - M_coeff * r2_max / v_c)
    C_0 = c_star_cert * (R_const - M_coeff / n - K_delta_cert * r2_max)
    eff_t2 = C_tt_pos - C_xt_sq / (4 * C_xx)
    min_Q = C_0 if eff_t2 >= 0 else (C_0 + eff_t2)
    if not (min_Q >= G_target):
        raise AssertionError(f"3-Jaw Vise completed square failed: min_Q={float(min_Q)} < G_target={float(G_target)}")

    # --- CHECK 9: Final exponential bound C_70a >= exp(log_T0_lo + G_target) > C70_target ---
    total_log_lo = log_T0_lo + G_target
    C70_lb = exp_iv(total_log_lo, 26)[0]
    if not (C70_lb > C70_target):
        raise AssertionError(f"Final bound failed: C70_lb={float(C70_lb)} <= C70_target={float(C70_target)}")

    summary = {
        "status": "PASS",
        "cert_sha256": sha256,
        "n": n,
        "j": j,
        "log_T0_lo": f"{float(log_T0_lo):.12f}",
        "K_th_exact_lo": f"{float(K_th_exact_lo):.10f}",
        "P_min_lb": f"{float(P_min_lb):.6e}",
        "c_star_exact_lo": f"{float(c_star_exact_lo):.10f}",
        "C_xx": f"{float(C_xx):.10f}",
        "eff_t2": f"{float(eff_t2):+.10f}",
        "min_Q": f"{float(min_Q):.10f}",
        "G_target": f"{float(G_target):.10f}",
        "C70_lb": f"{float(C70_lb):.12f}",
        "C70_target": f"{float(C70_target):.12f}",
        "margin": f"{float(C70_lb - C70_target):+.3e}",
    }
    if verbose:
        print("=== LAYER-1 ZERO-FLOAT EXACT RATIONAL VERIFICATION: PASS ===")
        for k_, v_ in summary.items():
            print(f"  {k_:18s}: {v_}")
    return summary


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "c70a_certificate.json")
    verify_certificate(path, verbose=True)
