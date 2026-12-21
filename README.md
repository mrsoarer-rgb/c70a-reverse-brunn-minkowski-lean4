# Reverse Brunn–Minkowski Constant (`C_70a`) — Strict Lower Bound `C_70a > 1.2028` via Cube + Cross-Polytope & Quantitative Reverse Brascamp–Lieb

Self-contained proof, three-layer exact verification suite (zero-float `Fraction` verifier, 50-digit `mpmath.iv` distinct-route verifier, 14-case hostile mutation suite, clean-room C99 checker), and standalone zero-Mathlib **Lean `v4.35.0`** formalization proving a new lower bound on Milman's reverse Brunn–Minkowski constant:

$$C_{70a} \;>\; \frac{12028}{10000} \;=\; 1.2028,$$

strictly exceeding both the prior finite certificate (`1.20194336`, `[Pin2026]`) and the entire cube–ball asymptotic ceiling $\exp(1/(2e)) \approx 1.20194336847\ldots$ (`+0.0008566` above the cube–ball limit) at explicit finite dimension $n = 10^9$ ($j = 367{,}879{,}441$).

- **Author:** Reid Ryo Kawane (ORCID: [0009-0001-5616-7112](https://orcid.org/0009-0001-5616-7112))
- **Companion Zenodo Preprint & Exact Verification Archive:** [doi:10.5281/zenodo.25373392](https://doi.org/10.5281/zenodo.25373392)
- **Target Track:** `C_70a` ([teorth/optimizationproblems](https://github.com/teorth/optimizationproblems/blob/main/constants/70a.md))
- **License:** Apache-2.0

## Method Overview (Zero Unproven Conjectures — No Mahler Conjecture)

1. **Body Pair (`Cube + Cross-Polytope`):** $B_1 = (1 - \theta)[-\tfrac12, \tfrac12]^n$ and $B_2 = r B_1^n$ ($r = \theta (n!)^{1/n} / 2$, $\theta = j/n = 367{,}879{,}441 / 10^9$). For every $u \in \mathrm{GL}(n, \mathbb{R})$ with $|\det u| = 1$, the exact zonotope mixed-volume expansion retains the $j$-th term
   $$|u(B_1) + B_2| \;\ge\; (1-\theta)^{n-j} r^j \sum_{|S|=n-j} \sqrt{\det(G_{S,S})} \, \mathrm{vol}_j\bigl(\pi_{F_S}(B_1^n)\bigr).$$
2. **Quantitative Matrix-Jensen Stability of Barthe's Reverse Brascamp–Lieb Inequality:** Inside Barthe's optimal-transport diffeomorphism $\Phi(y) = \sum p_i^{3/2}\tau(\langle y, u_i\rangle) u_i$, retaining the determinant AM–GM factor $S_2(y)$ and applying scalar trace-Jensen to the globally concave function $\psi(\lambda) = \log\lambda + \frac{8}{3}\left(\frac{c}{\lambda + c}\right)^2$ together with the Schur-complement operator convexity $0 \prec c(A+cI)^{-1} \preceq W_0 c(\Lambda+cI)^{-1} W_0^T$ and Mehler's $m = 1$ Hermite term proves
   $$\mathrm{vol}_j\bigl(\pi_F(B_1^n)\bigr) \;\ge\; \frac{2^j}{j!}\,\theta^{j/2}\exp\!\Bigl(\Delta_{\mathrm{diag}}(P_F) + c_* \sum_{i \ne k \in G_{\mathrm{low}}} P_{ik}^2 \Bigl(1 - \frac{P_{ik}^2}{p_i p_k}\Bigr)\Bigr)$$
   with certified continuum constant $c_* \ge 1116/100000 = 0.01116$.
3. **Three-Jaw $\mathrm{SL}(n)$ Vise (Direct Two-Case Proof):**
   - **Jaw 1 (Stretch off $O(n)$):** Schur–Horn on $\Lambda^{n-j}(G)$ + Darroch's integer-mean Poisson-binomial mode theorem yields $\ge \frac{1}{n+1}\exp(n D_1)$.
   - **Linear-in-$D_1$ Perturbation:** $\mathbb{E}_S[\frac12\|P_{F_S} - P_{F_S^{(0)}}\|_F^2] \le K_{\mathrm{pert}} n D_1$ (`K_pert <= 8.72`).
   - **Jaws 2 & 3 (AM–GM + Szász + Exact Hypergeometric 4th Moment + Scale-Free SOS Bound):** AM–GM + Szász collapses all of $\mathrm{SL}(n)$ to the uniform subset average; the single orthogonal invariant $m_4 = \frac{1}{n}\sum (U_0)_{ir}^4$ locks diagonal excess $\Delta_{\mathrm{diag}}$ against off-diagonal incoherence via $\min((x+y)^2, (x+y)^4) \le \frac{31}{20}x^4 + \frac{37}{4}y^2$, reducing the entire proof to one completed square $Q(x, t) \ge 713/10^6$.

## Machine-Verification Scope Box

| Layer | What Is Checked | Tooling / Dependencies |
| --- | --- | --- |
| **Lean 4.35.0** (`lean/C70aReverseBrunnMinkowski.lean`, packaged as `lean/PalomarChallenge.lean` + `lean/PalomarSolution.lean`) | 17 standalone zero-Mathlib Lean 4.35.0 target theorems (zero external imports, zero `sorry` in `PalomarSolution.lean`, zero `native_decide`, zero warnings, standard axioms only): 10 ordered-field algebraic/SOS/master theorems plus 7 hardcoded integer/rational parameter checks (including `cert_beats_pin2026_and_exp_1_over_2e` checking `12019433685 * 10000 < 12028 * 10000000000`). Convex bodies, `C_70a`, `exp`/`log`, transcendental continuum enclosures, and classical literature results (zonotope expansion, Barthe, Schur-Horn, Szasz, Darroch, Mehler, Robbins) are outside Lean and verified separately in the companion preprint and Layers 1-3 archive at doi:10.5281/zenodo.25373392. | Standalone Lean `v4.35.0` (`lake build` + `lake comparator --config=comparator.json --paranoid`, all 6 kernels) |
| **Layer 1** (`certificate/verify_c70a_exact.py`) | Zero-float exact `Fraction`/`isqrt` certification of Robbins `log T_0`, continuum `c_*` (closed-form antiderivative + monotonicity), `K_th`, `K_delta`, `off_ub`, `K_pert`, completed square, and `exp(log_T0 + G_target) > 12028/10000`. | Python 3 stdlib only (verified on `x86_64` Linux & `ARM64` macOS) |
| **Layer 2** (`certificate/verify_c70a_distinct_mpmath.py`) | 50-digit `mpmath.iv` interval arithmetic + independent Lipschitz+quadrature continuum route for `c_*` + SymPy symbolic verification of 5 core identities. | Python 3 + `mpmath` + `sympy` |
| **Layer 3** (`certificate/mutate_c70a.py` + `verify_c70a_c99.c`) | 14 targeted hostile mutations (all rejected for exact intended reason) + 1 positive control + clean-room C99 `-O3 -Wall -Wextra -Werror` replay. | Python 3 + C99 (`gcc`/`clang`) |
| **Prose / Published Theorems** | Exact zonotope mixed-volume expansion, Barthe (1998) diffeomorphism change of variables, Schur–Horn theorem on $\Lambda^k(G)$, Szász's inequality, Darroch (1964) mode theorem, Mehler's formula, and Robbins' (1955) factorial bounds. | Self-contained proof in companion paper |

## Quick Verification

```bash
# 1. Layer-1 zero-float exact rational certificate verifier (stdlib only)
python3 certificate/verify_c70a_exact.py

# 2. Layer-2 distinct mpmath.iv + SymPy verifier
python3 certificate/verify_c70a_distinct_mpmath.py

# 3. Layer-3 14-case hostile mutation suite + C99 clean-room replay
python3 certificate/mutate_c70a.py
cc -O3 -Wall -Wextra -Werror certificate/verify_c70a_c99.c -lm -o /tmp/verify_c70a_c99 && /tmp/verify_c70a_c99

# 4. Zero-Mathlib Lean 4.35.0 formalization & Palomar v0.4 packaging
cd lean && lake build C70aReverseBrunnMinkowski PalomarChallenge PalomarSolution
lake comparator --config=comparator.json --paranoid
```

## Palomar v0.4 Packaging

`lean/PalomarChallenge.lean` (213 lines, statement-only with `sorry` strictly on the 17 target theorems and zero `sorry` in definitions) and `lean/PalomarSolution.lean` (621 lines, zero external imports, zero `sorry`, zero `native_decide`, zero warnings) package the exact 17 target theorems from `lean/C70aReverseBrunnMinkowski.lean`, which is preserved unmodified to match the Zenodo SHA-256 manifest ([doi:10.5281/zenodo.25373392](https://doi.org/10.5281/zenodo.25373392)). The only internal adjustment in `r_eff_t2` replaces the theorem reference `cert_Cxx_pos` with `(by decide : 0 < r_Cxx.num)` so that definitions in `PalomarChallenge.lean` have zero transitive dependency on `sorryAx`. Metadata lives in `lean/formalization.yaml` (validated against `v0.4.schema.json`) and `lean/comparator.json`.
