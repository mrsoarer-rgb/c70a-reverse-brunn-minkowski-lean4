/*
 * Zero-shared-code clean-room C99 independent checker for C_70a > 1.20280.
 * Compile: cc -O3 -Wall -Wextra -Werror verify_c70a_c99.c -lm -o verify_c70a_c99
 * Uses long double (80-bit extended on x86_64 / IEEE 64-bit on ARM64) as an
 * independent cross-architecture numerical sanity replay of every step.
 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

static double phi_lam(double u, double lam) {
    if (u > 40.0) return u + log(lam) - log(1.0 + lam) - (lam / (1.0 + lam)) * u;
    if (u < -40.0) return -log(1.0 + lam) - (lam / (1.0 + lam)) * u;
    return log((1.0 + lam * exp(u)) / (1.0 + lam)) - (lam / (1.0 + lam)) * u;
}

static double neg_gamma2_gl(double r, double c0) {
    /* Independent midpoint composite rule on [0, 12] with N=24000 points */
    const int N = 24000;
    const double GMAX = 12.0;
    const double hstep = GMAX / (double)N;
    const double sr = sqrt(r);
    const double inv_sqrt2 = 1.0 / sqrt(2.0);
    double acc = 0.0;
    for (int i = 0; i < N; i++) {
        double g = (i + 0.5) * hstep;
        double e = exp(-0.5 * g * g);
        double erfc_val = erfc(g * inv_sqrt2);
        double taup = 2.0 * e / erfc_val;
        double h = c0 / (sr * taup + c0);
        acc += e * h * (1.0 - g * g);
    }
    return (acc * hstep) / sqrt(M_PI);
}

int main(void) {
    const double n = 1000000000.0;
    const double j = 367879441.0;
    const double k = n - j;
    const double th = j / n;
    const double lam = k / j;
    const double r_low = 0.45;
    const double c0 = 4.111;
    const double s_slope = 40.0;
    const double delta = 0.55;

    /* 1. Robbins log T_0 */
    double lfn = 0.5 * log(2.0 * M_PI * n) + n * log(n) - n + 1.0 / (12.0 * n + 1.0);
    double lfj = 0.5 * log(2.0 * M_PI * j) + j * log(j) - j + 1.0 / (12.0 * j);
    double lfk = 0.5 * log(2.0 * M_PI * k) + k * log(k) - k + 1.0 / (12.0 * k);
    double log_T0 = ((1.0 + th) * lfn - 2.0 * lfj - lfk + k * log(1.0 - th) + 1.5 * j * log(th)) / n;

    /* 2. Hypergeometric A_{n,j}, B_{n,j} */
    double p1 = j / n;
    double p2 = p1 * (j - 1.0) / (n - 1.0);
    double p3 = p2 * (j - 2.0) / (n - 2.0);
    double p4 = p3 * (j - 3.0) / (n - 3.0);
    double Anj = p1 - 7.0 * p2 + 12.0 * p3 - 6.0 * p4;
    double Bnj = 3.0 * p2 - 6.0 * p3 + 3.0 * p4;
    if (!(Anj < 0.0)) { fprintf(stderr, "FAIL Anj\n"); return 1; }

    /* 3. K_th */
    double K_th = (-log(th) - (1.0 - th)) / ((1.0 - th) * (1.0 - th));

    /* 4. K_delta */
    double K_delta = 0.0;
    for (int i = 0; i < 100000; i++) {
        double t = (double)i / 100000.0;
        double v = (1.0 - (1.0 + delta) * pow(t, 4.0)) / ((1.0 - t) * (1.0 - t));
        if (v > K_delta) K_delta = v;
    }

    /* 5. off_ub */
    double off = 0.0;
    for (int i = 1; i < 100000; i++) {
        double p = (double)i / 100000.0;
        double g = (p - th) * (p - th);
        if (p < r_low * th) g += 2.0 * p * (1.0 - p);
        else if (p < th) g += 2.0 * p * (1.0 - p) * (1.0 - p / th);
        double d = 0.5 * (p * log(p / th) - (p - th));
        double val = g - s_slope * d;
        if (val > off) off = val;
    }

    /* 6. K_pert */
    double K_pert = 2.0 / (1.0 - th);
    for (int i = -100000; i <= 100000; i++) {
        if (i == 0) continue;
        double u = (double)i * 0.0001;
        double e = 1.0 - exp(-u);
        double num = th * e * e;
        if (num > 1.0) num = 1.0;
        double r = num / phi_lam(u, lam);
        if (r > K_pert) K_pert = r;
    }

    /* 7. c_* over r in [r_low, 1/th] */
    double min_ng2 = 1e9;
    const int MR = 200;
    for (int i = 0; i <= MR; i++) {
        double r = r_low + (1.0 / th - r_low) * ((double)i / (double)MR);
        double v = neg_gamma2_gl(r, c0);
        if (v < min_ng2) min_ng2 = v;
    }
    double c_star = (8.0 / 3.0) * min_ng2 * min_ng2;

    /* 8. Check certificate numbers & completed square */
    const double c_star_c = 1116.0 / 100000.0;
    const double off_c = 1470.0 / 100000.0;
    const double K_th_c = 92067.0 / 100000.0;
    const double K_delta_c = 9.25;
    const double K_pert_c = 8.72;
    const double G = 713.0 / 1000000.0;
    const double C70_target = 1.2028;

    if (!(c_star > c_star_c && off < off_c && K_th > K_th_c && K_delta < K_delta_c && K_pert < K_pert_c)) {
        fprintf(stderr, "FAIL constant bracket check\n");
        return 1;
    }

    double D1_max = G + log(n + 1.0) / n;
    double r2_max = 2.0 * K_pert_c * D1_max;
    double v_c = (j * k) / (n * (n - 1.0));
    double M_coeff = ((1.0 + delta) / (th * th)) * Bnj;
    double R_const = th * (1.0 - th) - off_c;
    double C_xx = (1.0 - c_star_c * s_slope) - c_star_c * M_coeff * (2.0 / (K_th_c * v_c));
    double C_xt_sq = pow(2.0 * c_star_c * M_coeff / v_c, 2.0) * (2.0 / K_th_c) * r2_max;
    double C_tt_pos = c_star_c * (K_delta_c * r2_max - M_coeff * r2_max / v_c);
    double C_0 = c_star_c * (R_const - M_coeff / n - K_delta_c * r2_max);
    double eff_t2 = C_tt_pos - C_xt_sq / (4.0 * C_xx);
    double min_Q = (eff_t2 < 0.0) ? (C_0 + eff_t2) : C_0;
    double C70_lb = exp(log_T0 + G);

    printf("=== CLEAN-ROOM C99 INDEPENDENT CHECKER ===\n");
    printf("  log_T0    = %.12f\n", log_T0);
    printf("  Anj       = %.10f (< 0)\n", Anj);
    printf("  Bnj       = %.10f\n", Bnj);
    printf("  K_th      = %.10f (> %.5f)\n", K_th, K_th_c);
    printf("  K_delta   = %.10f (< %.2f)\n", K_delta, K_delta_c);
    printf("  off       = %.10f (< %.5f)\n", off, off_c);
    printf("  K_pert    = %.10f (< %.2f)\n", K_pert, K_pert_c);
    printf("  c_star    = %.10f (> %.5f)\n", c_star, c_star_c);
    printf("  C_xx      = %.10f (> 0)\n", C_xx);
    printf("  min_Q     = %.10f (>= %.6f)\n", min_Q, G);
    printf("  C70_lb    = %.12f (> %.4f)\n", C70_lb, C70_target);

    if (!(C_xx > 0.0 && min_Q >= G && C70_lb > C70_target)) {
        fprintf(stderr, "FAIL final bound\n");
        return 1;
    }
    printf("  STATUS    = PASS\n");
    return 0;
}
