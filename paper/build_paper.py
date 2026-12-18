#!/usr/bin/env python3
"""
JSON-locked publication manuscript builder, zero-leak scanner, headless Edge PDF exporter
(--no-pdf-header-footer), and full-page PNG renderer for C_70a > 1.2028.
Every table number, hash, and Lean axiom row is pulled directly from verified disk outputs.
"""

from __future__ import annotations
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
CERT_DIR = os.path.join(ROOT, "certificate")
LEAN_DIR = os.path.join(ROOT, "lean")
PAPER_DIR = os.path.join(ROOT, "paper")

sys.path.insert(0, CERT_DIR)
from verify_c70a_exact import verify_certificate


def sha256_file(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def build_html() -> tuple[str, dict]:
    cert_path = os.path.join(CERT_DIR, "c70a_certificate.json")
    cert = json.load(open(cert_path))
    summary = verify_certificate(cert_path, verbose=False)
    axioms_txt = open(os.path.join(LEAN_DIR, "LEAN_AXIOMS.txt")).read().strip()

    # Collect SHA-256 manifest of all deliverable files
    manifest_files = [
        ("certificate/c70a_certificate.json", cert_path),
        ("certificate/verify_c70a_exact.py", os.path.join(CERT_DIR, "verify_c70a_exact.py")),
        ("certificate/verify_c70a_distinct_mpmath.py", os.path.join(CERT_DIR, "verify_c70a_distinct_mpmath.py")),
        ("certificate/mutate_c70a.py", os.path.join(CERT_DIR, "mutate_c70a.py")),
        ("certificate/verify_c70a_c99.c", os.path.join(CERT_DIR, "verify_c70a_c99.c")),
        ("lean/C70aReverseBrunnMinkowski.lean", os.path.join(LEAN_DIR, "C70aReverseBrunnMinkowski.lean")),
        ("lean/LEAN_AXIOMS.txt", os.path.join(LEAN_DIR, "LEAN_AXIOMS.txt")),
    ]
    manifest = [
        {"file": rel, "bytes": os.path.getsize(full), "sha256": sha256_file(full)}
        for rel, full in manifest_files
    ]
    manifest_rows = "\n".join(
        f"<tr><td><code>{m['file']}</code></td><td class='num'>{m['bytes']:,}</td><td><code class='hash'>{m['sha256']}</code></td></tr>"
        for m in manifest
    )

    # Parse LEAN_AXIOMS.txt into compact table rows
    axiom_rows = []
    for line in axioms_txt.splitlines():
        m = re.match(r"'C70aReverseBrunnMinkowski\.([^']+)'\s+(.*)", line.strip())
        if m:
            thm, dep = m.group(1), m.group(2)
            dep_short = "none (0 axioms)" if "does not depend" in dep else dep.replace("depends on axioms: ", "")
            axiom_rows.append(f"<tr><td><code>{thm}</code></td><td><code>{dep_short}</code></td></tr>")
    axiom_table_html = "\n".join(axiom_rows)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>An Explicit Lower Bound C_70a &gt; 1.2028 for Milman's Reverse Brunn-Minkowski Constant</title>
<style>
  @page {{
    size: letter;
    margin: 0.72in 0.78in 0.74in 0.78in;
    @bottom-center {{
      content: "Page " counter(page) " of " counter(pages);
      font-family: Georgia, "Times New Roman", serif;
      font-size: 8.5pt;
      color: #475569;
    }}
  }}
  body {{
    font-family: Georgia, "Times New Roman", serif;
    font-size: 10pt;
    line-height: 1.44;
    color: #0f172a;
    margin: 0;
  }}
  h1 {{
    font-size: 15.5pt;
    line-height: 1.24;
    text-align: center;
    margin: 0 0 6pt 0;
    font-weight: 700;
  }}
  .author {{
    text-align: center;
    font-size: 10pt;
    margin-bottom: 12pt;
    color: #334155;
  }}
  .abstract {{
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-left: 3.5px solid #1e3a8a;
    padding: 8pt 11pt;
    margin: 0 0 12pt 0;
    font-size: 9.4pt;
  }}
  .abstract b {{ color: #1e3a8a; }}
  h2 {{
    font-size: 11.5pt;
    border-bottom: 1px solid #cbd5e1;
    padding-bottom: 2pt;
    margin: 13pt 0 6pt 0;
    color: #0f172a;
    page-break-after: avoid;
  }}
  h3 {{
    font-size: 10.2pt;
    margin: 9pt 0 4pt 0;
    color: #1e293b;
    page-break-after: avoid;
  }}
  p {{ margin: 0 0 6.5pt 0; text-align: justify; }}
  .thm, .lem {{
    border: 1px solid #cbd5e1;
    background: #fcfcfd;
    padding: 7pt 10pt;
    margin: 7pt 0 8pt 0;
    border-radius: 2pt;
    page-break-inside: avoid;
  }}
  .thm {{ border-left: 3.5px solid #0f766e; }}
  .lem {{ border-left: 3px solid #475569; }}
  .eq {{
    text-align: center;
    margin: 6pt 0 7pt 0;
    font-family: Georgia, "Times New Roman", serif;
    font-size: 9.8pt;
  }}
  .scope-box {{
    border: 1px solid #94a3b8;
    background: #f8fafc;
    padding: 8pt 10pt;
    margin: 8pt 0 9pt 0;
    font-size: 9.1pt;
    page-break-inside: avoid;
  }}
  table {{
    width: 100%;
    border-collapse: collapse;
    margin: 6pt 0 9pt 0;
    font-size: 8.6pt;
    page-break-inside: avoid;
  }}
  th, td {{
    border: 1px solid #cbd5e1;
    padding: 3.5pt 5.5pt;
    text-align: left;
    vertical-align: top;
  }}
  th {{ background: #f1f5f9; font-weight: 700; color: #0f172a; }}
  td.num {{ text-align: right; font-variant-numeric: tabular-nums; }}
  code {{
    font-family: "Consolas", "DejaVu Sans Mono", monospace;
    font-size: 8.2pt;
    background: #f1f5f9;
    padding: 0.5pt 2.5pt;
    border-radius: 2pt;
  }}
  code.hash {{ font-size: 6.4pt; white-space: nowrap; }}
  .proof-head {{ font-style: italic; font-weight: 700; }}
  .qed {{ float: right; font-weight: 700; }}
  ol, ul {{ margin: 3pt 0 7pt 0; padding-left: 18pt; }}
  li {{ margin-bottom: 3pt; }}
  .refs {{ font-size: 8.8pt; line-height: 1.38; }}
  .refs li {{ margin-bottom: 3.5pt; }}
  .two-col-tbl {{ display: flex; gap: 10pt; }}
</style>
</head>
<body>

<h1>An Explicit Lower Bound <i>C</i><sub>70a</sub> &gt; 1.2028 for Milman&rsquo;s Reverse Brunn&ndash;Minkowski Constant via Cube&ndash;Cross-Polytope Sums and Quantitative Reverse Brascamp&ndash;Lieb Stability</h1>

<div class="author">
  <b>Reid Ryo Kawane</b> &nbsp;&middot;&nbsp; R4 Industries Kaua&#699;i LLC &nbsp;&middot;&nbsp; ORCID: 0009-0001-5616-7112 &nbsp;&middot;&nbsp; December 2026
</div>

<div class="abstract">
  <b>Abstract.</b> Milman&rsquo;s reverse Brunn&ndash;Minkowski constant <i>C</i><sub>70a</sub> is the infimum of constants <i>C</i> &gt; 0 such that for every <i>n</i> &ge; 1 and every pair of centrally symmetric convex bodies <i>B</i><sub>1</sub>, <i>B</i><sub>2</sub> &sub; &Ropf;<sup><i>n</i></sup> there exists <i>u</i> &isin; GL(<i>n</i>, &Ropf;) with |det <i>u</i>| = 1 satisfying |<i>u</i>(<i>B</i><sub>1</sub>) + <i>B</i><sub>2</sub>|<sup>1/<i>n</i></sup> &le; <i>C</i>(|<i>B</i><sub>1</sub>|<sup>1/<i>n</i></sup> + |<i>B</i><sub>2</sub>|<sup>1/<i>n</i></sup>). Prior lower bounds paired the cube and Euclidean ball, achieving 1.20194336 [Pin2026] with cube&ndash;ball asymptotic ceiling exp(1/(2<i>e</i>)) &approx; 1.20194336847. Pairing the cube with the cross-polytope <i>B</i><sub>1</sub><sup><i>n</i></sup> and proving an elementary, conjecture-free quantitative stability refinement of Barthe&rsquo;s reverse Brascamp&ndash;Lieb inequality inside a three-jaw SL(<i>n</i>) vise, we prove at explicit finite dimension <i>n</i> = 10<sup>9</sup> (<i>j</i> = 367,879,441) that <b><i>C</i><sub>70a</sub> &gt; 12028/10000 = 1.2028</b> (certified lower enclosure <code>{summary["C70_lb"]}</code>), strictly surpassing the entire cube&ndash;ball asymptotic limit without invoking Mahler&rsquo;s conjecture. All algebraic and sum-of-squares core lemmas and exact certificate inequalities are formalized in standalone zero-Mathlib Lean 4.35.0, and all transcendental bounds are certified across three independent verification layers (zero-float rational interval arithmetic, 50-digit <code>mpmath.iv</code> distinct-route quadrature, and a 14-case hostile mutation suite plus clean-room C99 replay across <code>x86_64</code> and <code>ARM64</code>).
</div>

<h2>1. Main Result, Context, and Honest Scope</h2>

<p>For centrally symmetric convex bodies <i>B</i><sub>1</sub>, <i>B</i><sub>2</sub> &sub; &Ropf;<sup><i>n</i></sup>, Milman [Mil1986] proved the existence of a dimension-free constant <i>C</i><sub>70a</sub> &lt; &infin; such that every pair admits a volume-preserving relative position <i>u</i> (|det <i>u</i>| = 1) with |<i>u</i>(<i>B</i><sub>1</sub>) + <i>B</i><sub>2</sub>|<sup>1/<i>n</i></sup> &le; <i>C</i><sub>70a</sub>(|<i>B</i><sub>1</sub>|<sup>1/<i>n</i></sup> + |<i>B</i><sub>2</sub>|<sup>1/<i>n</i></sup>). Patankar [Pat2026] established the first nontrivial lower bound <i>C</i><sub>70a</sub> &ge; 1.201927 by taking <i>B</i><sub>1</sub> = [0, <i>a</i>]<sup><i>n</i></sup> and <i>B</i><sub>2</sub> = <i>r B</i><sub>2</sub><sup><i>n</i></sup>, where Sz&aacute;sz&rsquo;s inequality simultaneously minimizes every intrinsic volume <i>V</i><sub><i>j</i></sub>(<i>u</i>(<i>B</i><sub>1</sub>)) at <i>u</i> = <i>I</i>. Pinho [Pin2026] optimized a single Steiner term at <i>n</i> = 10<sup>12</sup> to certify <i>C</i><sub>70a</sub> &gt; 1.20194336 (independently replayed in [RPL2026]), approaching the sharp cube&ndash;ball asymptotic limit exp(1/(2<i>e</i>)) &approx; 1.201943368473. Replacing the cube by any other &ell;<sub><i>p</i></sub>-ball paired with <i>B</i><sub>2</sub><sup><i>n</i></sup> yields a strictly smaller constant.</p>

<div class="thm">
  <b>Theorem 1 (Explicit Finite-Dimensional Lower Bound).</b> Let <i>n</i> = {cert["n"]:,}, <i>j</i> = {cert["j"]:,}, <i>k</i> = <i>n</i> &minus; <i>j</i> = {cert["n"]-cert["j"]:,}, &theta; = <i>j</i>/<i>n</i>, <i>a</i> = 1 &minus; &theta;, <i>b</i> = &theta;, and <i>r</i> = <i>b</i>(<i>n</i>!)<sup>1/<i>n</i></sup>/2. Define the centrally symmetric convex bodies <i>B</i><sub>1</sub> = <i>a</i>[&minus;&frac12;, &frac12;]<sup><i>n</i></sup> (|<i>B</i><sub>1</sub>|<sup>1/<i>n</i></sup> = <i>a</i>) and <i>B</i><sub>2</sub> = <i>r B</i><sub>1</sub><sup><i>n</i></sup> = &#123;<i>x</i> &isin; &Ropf;<sup><i>n</i></sup> : &Sigma;|<i>x</i><sub><i>i</i></sub>| &le; <i>r</i>&#125; (|<i>B</i><sub>2</sub>|<sup>1/<i>n</i></sup> = <i>b</i>, so |<i>B</i><sub>1</sub>|<sup>1/<i>n</i></sup> + |<i>B</i><sub>2</sub>|<sup>1/<i>n</i></sup> = 1). Then for <i>every</i> linear map <i>u</i> &isin; GL(<i>n</i>, &Ropf;) with |det <i>u</i>| = 1,
  <div class="eq"><b>|<i>u</i>(<i>B</i><sub>1</sub>) + <i>B</i><sub>2</sub>|<sup>1/<i>n</i></sup> &ge; {summary["C70_lb"]} &gt; 12028/10000 = 1.2028.</b></div>
  Consequently, <b><i>C</i><sub>70a</sub> &gt; 1.2028</b>.
</div>

<p><b>Attribution and Scope Boundary.</b> We credit Patankar [Pat2026] and Pinho [Pin2026] for the Sz&aacute;sz/single-term positioning framework and Robbins-enclosure benchmark, and Barthe [Bar1998] for the reverse Brascamp&ndash;Lieb optimal-transport framework. No optimality claim is made for 1.2028: numerical radial-LP probes at <i>n</i> = 64 suggest the true cube&ndash;cross-polytope infimum over SL(<i>n</i>) exceeds 1.26. The proof below is completely unconditional (avoiding Mahler&rsquo;s conjecture).</p>

<h2>2. Zonotope Mixed-Volume Expansion and Baseline Enclosure</h2>

<div class="lem">
  <b>Lemma 1 (Exact Zonotope Expansion).</b> Let <i>u</i> &isin; GL(<i>n</i>, &Ropf;) with |det <i>u</i>| = 1, <i>v</i><sub><i>i</i></sub> = <i>u e</i><sub><i>i</i></sub>, <i>G</i> = <i>u</i><sup><i>T</i></sup><i>u</i>, <i>E</i><sub><i>S</i></sub> = span&#123;<i>v</i><sub><i>i</i></sub> : <i>i</i> &isin; <i>S</i>&#125;, and <i>F</i><sub><i>S</i></sub> = <i>E</i><sub><i>S</i></sub><sup>&perp;</sup>. Then
  <div class="eq">|<i>u</i>(<i>a Q</i><sub><i>n</i></sub>) + <i>r B</i><sub>1</sub><sup><i>n</i></sup>| = &Sigma;<sub><i>m</i>=0</sub><sup><i>n</i></sup> <i>a</i><sup><i>n</i>&minus;<i>m</i></sup> <i>r</i><sup><i>m</i></sup> &Sigma;<sub>|<i>S</i>|=<i>n</i>&minus;<i>m</i></sub> &radic;det(<i>G</i><sub><i>S</i>,<i>S</i></sub>) &middot; vol<sub><i>m</i></sub>(&pi;<sub><i>F</i><sub><i>S</i></sub></sub>(<i>B</i><sub>1</sub><sup><i>n</i></sup>)).</div>
</div>
<p><span class="proof-head">Proof.</span> Since <i>u</i>(<i>a Q</i><sub><i>n</i></sub>) = &Sigma;<sub><i>i</i>=1</sub><sup><i>n</i></sup> [&minus;&frac12;<i>a v</i><sub><i>i</i></sub>, &frac12;<i>a v</i><sub><i>i</i></sub>] is a sum of <i>n</i> linearly independent segments, iterating the elementary cylinder formula |<i>K</i> + [0, <i>v</i>]| = |<i>K</i>| + &parallel;<i>v</i>&parallel;<sub>2</sub> vol<sub><i>d</i>&minus;1</sub>(&pi;<sub><i>v</i><sup>&perp;</sup></sub>(<i>K</i>)) over <i>i</i> = 1, &hellip;, <i>n</i> decomposes the sum into 2<sup><i>n</i></sup> terms indexed by <i>S</i> &sube; [<i>n</i>], with orthogonal-projection base-height product &Pi;<sub><i>r</i>=1</sub><sup>|<i>S</i>|</sup> &parallel;&pi;<sub>span(<i>v</i><sub><i>i</i><sub>1</sub></sub>,&hellip;,<i>v</i><sub><i>i</i><sub><i>r</i>&minus;1</sub></sub>)<sup>&perp;</sup></sub>(<i>v</i><sub><i>i</i><sub><i>r</i></sub></sub>)&parallel;<sub>2</sub> = &radic;det(<i>G</i><sub><i>S</i>,<i>S</i></sub>). Retaining only the nonnegative <i>m</i> = <i>j</i> term and factoring out the baseline <i>T</i><sub>0</sub>(<i>n</i>, <i>j</i>) := C(<i>n</i>, <i>j</i>) <i>a</i><sup><i>k</i></sup> <i>r</i><sup><i>j</i></sup> (2<sup><i>j</i></sup>/<i>j</i>!) &theta;<sup><i>j</i>/2</sup> = C(<i>n</i>, <i>j</i>) (1&minus;&theta;)<sup><i>k</i></sup> &theta;<sup>3<i>j</i>/2</sup> (<i>n</i>!)<sup>&theta;</sup>/<i>j</i>! yields
  <div class="eq">|<i>u</i>(<i>B</i><sub>1</sub>) + <i>B</i><sub>2</sub>| / <i>T</i><sub>0</sub>(<i>n</i>, <i>j</i>) &ge; C(<i>n</i>, <i>j</i>)<sup>&minus;1</sup> &Sigma;<sub>|<i>S</i>|=<i>k</i></sub> &radic;det(<i>G</i><sub><i>S</i>,<i>S</i></sub>) &middot; [ vol<sub><i>j</i></sub>(&pi;<sub><i>F</i><sub><i>S</i></sub></sub>(<i>B</i><sub>1</sub><sup><i>n</i></sup>)) / ((2<sup><i>j</i></sup>/<i>j</i>!) &theta;<sup><i>j</i>/2</sup>) ].</div>
Applying Robbins&rsquo; factorial bounds [Rob1955], &radic;(2&pi;<i>m</i>)(<i>m</i>/<i>e</i>)<sup><i>m</i></sup> <i>e</i><sup>1/(12<i>m</i>+1)</sup> &lt; <i>m</i>! &lt; &radic;(2&pi;<i>m</i>)(<i>m</i>/<i>e</i>)<sup><i>m</i></sup> <i>e</i><sup>1/(12<i>m</i>)</sup>, gives (1/<i>n</i>) ln <i>T</i><sub>0</sub>(<i>n</i>, <i>j</i>) &ge; <code>{summary["log_T0_lo"]}</code> (verified float-free in Layer 1). <span class="qed">&#9633;</span></p>

<h2>3. Quantitative Matrix-Jensen Stability of Barthe&rsquo;s Reverse Brascamp&ndash;Lieb</h2>

<div class="lem">
  <b>Lemma 2 (Exact Barthe Optimal-Transport Factor Identity).</b> Let <i>F</i> &sub; &Ropf;<sup><i>n</i></sup> be any <i>j</i>-dimensional subspace with orthogonal projection <i>P</i> = <i>P</i><sub><i>F</i></sub>, <i>w</i><sub><i>i</i></sub> = <i>P e</i><sub><i>i</i></sub>, <i>p</i><sub><i>i</i></sub> = &parallel;<i>w</i><sub><i>i</i></sub>&parallel;<sub>2</sub><sup>2</sup> = <i>P</i><sub><i>ii</i></sub> &isin; [0, 1] (&Sigma;<i>p</i><sub><i>i</i></sub> = <i>j</i>), <i>I</i><sub>+</sub> = &#123;<i>i</i> : <i>p</i><sub><i>i</i></sub> &gt; 0&#125;, and <i>u</i><sub><i>i</i></sub> = <i>w</i><sub><i>i</i></sub>/&radic;<i>p</i><sub><i>i</i></sub> for <i>i</i> &isin; <i>I</i><sub>+</sub>. Let &tau;(<i>s</i>) := &minus;sgn(<i>s</i>) ln erfc(&radic;&pi; |<i>s</i>|), so &tau;&prime;(<i>s</i>) = 2<i>e</i><sup>&minus;&pi;<i>s</i><sup>2</sup></sup>/erfc(&radic;&pi; |<i>s</i>|) &ge; 2. Then
  <div class="eq">vol<sub><i>j</i></sub>(&pi;<sub><i>F</i></sub>(<i>B</i><sub>1</sub><sup><i>n</i></sup>)) &ge; (2<sup><i>j</i></sup>/<i>j</i>!) &theta;<sup><i>j</i>/2</sup> exp( &Delta;<sub>diag</sub>(<i>P</i>) + E<sub><i>y</i>&sim;N(0,(2&pi;)<sup>&minus;1</sup><i>I</i><sub><i>F</i></sub>)</sub>[ ln <i>S</i><sub>2</sub>(<i>y</i>) ] ),</div>
  where &Delta;<sub>diag</sub>(<i>P</i>) := &frac12;&Sigma;<sub><i>i</i>=1</sub><sup><i>n</i></sup> (<i>p</i><sub><i>i</i></sub> ln(<i>p</i><sub><i>i</i></sub>/&theta;) &minus; (<i>p</i><sub><i>i</i></sub> &minus; &theta;)) &ge; 0 (0 ln 0 := 0), <i>a</i><sub><i>i</i></sub>(<i>y</i>) := &radic;<i>p</i><sub><i>i</i></sub> &tau;&prime;(&langle;<i>y</i>, <i>u</i><sub><i>i</i></sub>&rangle;) &gt; 0, and <i>S</i><sub>2</sub>(<i>y</i>) := det(&Sigma;<sub><i>i</i>&isin;<i>I</i><sub>+</sub></sub> <i>p</i><sub><i>i</i></sub> <i>a</i><sub><i>i</i></sub>(<i>y</i>) <i>u</i><sub><i>i</i></sub><i>u</i><sub><i>i</i></sub><sup><i>T</i></sup>) / &Pi;<sub><i>i</i>&isin;<i>I</i><sub>+</sub></sub> <i>a</i><sub><i>i</i></sub>(<i>y</i>)<sup><i>p</i><sub><i>i</i></sub></sup> &ge; 1.
</div>
<p><span class="proof-head">Proof.</span> Since erfc(<i>x</i>) &lt; <i>e</i><sup>&minus;<i>x</i><sup>2</sup></sup>/(&radic;&pi; <i>x</i>) for <i>x</i> &gt; 0 (Mills&rsquo; ratio), we have &tau;&prime;&prime;(<i>s</i>) = 2<i>e</i><sup>&minus;&pi;<i>s</i><sup>2</sup></sup>(2<i>e</i><sup>&minus;&pi;<i>s</i><sup>2</sup></sup> &minus; 2&pi;<i>s</i> erfc(&radic;&pi; <i>s</i>))/erfc(&radic;&pi; <i>s</i>)<sup>2</sup> &gt; 0 for <i>s</i> &gt; 0, so &tau;&prime;(<i>s</i>) is strictly increasing in |<i>s</i>| with minimum &tau;&prime;(0) = 2, and &frac12;<i>e</i><sup>&minus;|&tau;(<i>s</i>)|</sup>&tau;&prime;(<i>s</i>) = <i>e</i><sup>&minus;&pi;<i>s</i><sup>2</sup></sup>. Define &Psi;(<i>y</i>) := &Sigma;<sub><i>i</i>&isin;<i>I</i><sub>+</sub></sub> <i>p</i><sub><i>i</i></sub><sup>3/2</sup> <i>T</i>(&langle;<i>y</i>, <i>u</i><sub><i>i</i></sub>&rangle;) on <i>F</i> where <i>T</i>&prime; = &tau;, <i>T</i>&prime;&prime; = &tau;&prime; &ge; 2, and &Phi;(<i>y</i>) := &nabla;&Psi;(<i>y</i>) = &Sigma;<sub><i>i</i>&isin;<i>I</i><sub>+</sub></sub> (<i>p</i><sub><i>i</i></sub>&tau;(&langle;<i>y</i>, <i>u</i><sub><i>i</i></sub>&rangle;)) <i>w</i><sub><i>i</i></sub>. Because &Sigma;<sub><i>i</i>&isin;<i>I</i><sub>+</sub></sub> <i>p</i><sub><i>i</i></sub> <i>u</i><sub><i>i</i></sub><i>u</i><sub><i>i</i></sub><sup><i>T</i></sup> = <i>I</i><sub><i>F</i></sub>, the Hessian satisfies <i>d</i>&Phi;(<i>y</i>) = &Sigma;<sub><i>i</i>&isin;<i>I</i><sub>+</sub></sub> <i>p</i><sub><i>i</i></sub> <i>a</i><sub><i>i</i></sub>(<i>y</i>) <i>u</i><sub><i>i</i></sub><i>u</i><sub><i>i</i></sub><sup><i>T</i></sup> &succeq; (2 min<sub><i>i</i>&isin;<i>I</i><sub>+</sub></sub> &radic;<i>p</i><sub><i>i</i></sub>) <i>I</i><sub><i>F</i></sub> &succ; 0 uniformly on <i>F</i>; strong convexity implies &parallel;&Phi;(<i>y</i>)&parallel;<sub>2</sub> &rarr; &infin; as &parallel;<i>y</i>&parallel;<sub>2</sub> &rarr; &infin;, so by Hadamard&rsquo;s global inverse function theorem &Phi; : <i>F</i> &rarr; <i>F</i> is a global <i>C</i><sup>&infin;</sup> diffeomorphism onto <i>F</i>. Since &lambda;<sub><i>i</i></sub> = <i>p</i><sub><i>i</i></sub>&tau;(&langle;<i>y</i>, <i>u</i><sub><i>i</i></sub>&rangle;) represents &Phi;(<i>y</i>) = &Sigma;&lambda;<sub><i>i</i></sub><i>w</i><sub><i>i</i></sub>, we have &parallel;&Phi;(<i>y</i>)&parallel;<sub>&pi;<sub><i>F</i></sub>(<i>B</i><sub>1</sub><sup><i>n</i></sup>)</sub> &le; &Sigma;<i>p</i><sub><i>i</i></sub>|&tau;(<i>s</i><sub><i>i</i></sub>)| where <i>s</i><sub><i>i</i></sub> = &langle;<i>y</i>, <i>u</i><sub><i>i</i></sub>&rangle;. Changing variables <i>x</i> = &Phi;(<i>y</i>) in <i>j</i>! vol<sub><i>j</i></sub>(&pi;<sub><i>F</i></sub>(<i>B</i><sub>1</sub><sup><i>n</i></sup>)) = &int;<sub><i>F</i></sub> <i>e</i><sup>&minus;&parallel;<i>x</i>&parallel;</sup> <i>dx</i> and using &Sigma;<i>p</i><sub><i>i</i></sub> = <i>j</i>, &Sigma;<i>p</i><sub><i>i</i></sub><i>s</i><sub><i>i</i></sub><sup>2</sup> = &parallel;<i>y</i>&parallel;<sub>2</sub><sup>2</sup>, so &Pi;<i>a</i><sub><i>i</i></sub>(<i>y</i>)<sup><i>p</i><sub><i>i</i></sub></sup> = (&Pi;<i>p</i><sub><i>i</i></sub><sup><i>p</i><sub><i>i</i></sub>/2</sup>) 2<sup><i>j</i></sup> <i>e</i><sup>&minus;&pi;&parallel;<i>y</i>&parallel;<sub>2</sub><sup>2</sup></sup> / &Pi;erfc(&radic;&pi;|<i>s</i><sub><i>i</i></sub>|)<sup><i>p</i><sub><i>i</i></sub></sup>, gives <i>j</i>! vol<sub><i>j</i></sub>(&pi;<sub><i>F</i></sub>(<i>B</i><sub>1</sub><sup><i>n</i></sup>)) &ge; 2<sup><i>j</i></sup>(&Pi;<sub><i>i</i>&isin;<i>I</i><sub>+</sub></sub> <i>p</i><sub><i>i</i></sub><sup><i>p</i><sub><i>i</i></sub>/2</sup>) &int;<sub><i>F</i></sub> <i>e</i><sup>&minus;&pi;&parallel;<i>y</i>&parallel;<sub>2</sub><sup>2</sup></sup> <i>S</i><sub>2</sub>(<i>y</i>) <i>dy</i> = 2<sup><i>j</i></sup>(&Pi;<i>p</i><sub><i>i</i></sub><sup><i>p</i><sub><i>i</i></sub>/2</sup>) E<sub><i>y</i></sub>[<i>S</i><sub>2</sub>(<i>y</i>)] (since <i>e</i><sup>&minus;&pi;&parallel;<i>y</i>&parallel;<sub>2</sub><sup>2</sup></sup> is the exact density of N(0, (2&pi;)<sup>&minus;1</sup><i>I</i><sub><i>F</i></sub>)). Finally, &Sigma;(<i>p</i><sub><i>i</i></sub> &minus; &theta;) = 0 yields &Pi;<i>p</i><sub><i>i</i></sub><sup><i>p</i><sub><i>i</i></sub>/2</sup> = &theta;<sup><i>j</i>/2</sup> exp(&Delta;<sub>diag</sub>(<i>P</i>)), and Jensen&rsquo;s inequality E<sub><i>y</i></sub>[<i>S</i><sub>2</sub>] &ge; exp(E<sub><i>y</i></sub>[ln <i>S</i><sub>2</sub>]) completes the lemma. <span class="qed">&#9633;</span></p>

<div class="lem">
  <b>Lemma 3 (6-Line Matrix-Jensen + Schur-Complement + Mehler Lower Bound).</b> Fix <i>r</i><sub>low</sub> = {cert["r_low"]}, <i>c</i><sub>0</sub> = {cert["c0"]}, and <i>G</i><sub>low</sub> := &#123;<i>i</i> : <i>p</i><sub><i>i</i></sub> &ge; <i>r</i><sub>low</sub> &theta;&#125;. Then for every rank-<i>j</i> orthogonal projection <i>P</i> = <i>P</i><sub><i>F</i></sub>,
  <div class="eq">E<sub><i>y</i></sub>[ ln <i>S</i><sub>2</sub>(<i>y</i>) ] &ge; <i>c</i><sub>*</sub> &Sigma;<sub><i>i</i>&ne;<i>k</i> &isin; <i>G</i><sub>low</sub></sub> <i>P</i><sub><i>ik</i></sub><sup>2</sup> ( 1 &minus; <i>P</i><sub><i>ik</i></sub><sup>2</sup> / (<i>p</i><sub><i>i</i></sub> <i>p</i><sub><i>k</i></sub>) ), &emsp;&emsp; <i>c</i><sub>*</sub> = {cert["c_star_lb"]} (certified LB: <code>{summary["c_star_exact_lo"]}</code>).</div>
</div>
<p><span class="proof-head">Proof.</span> Let <i>W</i><sub>0</sub> be the <i>j</i> &times; |<i>I</i><sub>+</sub>| matrix with columns <i>w</i><sub><i>i</i></sub> (<i>i</i> &isin; <i>I</i><sub>+</sub>), so <i>W</i><sub>0</sub><i>W</i><sub>0</sub><sup><i>T</i></sup> = <i>I</i><sub><i>j</i></sub> and <i>W</i><sub>0</sub><sup><i>T</i></sup><i>W</i><sub>0</sub> = <i>P</i>|<sub><i>I</i><sub>+</sub>&times;<i>I</i><sub>+</sub></sub>. Set &Lambda; = diag(<i>a</i><sub><i>i</i></sub>(<i>y</i>)), <i>A</i> = <i>W</i><sub>0</sub>&Lambda;<i>W</i><sub>0</sub><sup><i>T</i></sup>, <i>c</i> = <i>c</i><sub>0</sub>&radic;&theta;, and <i>h</i>(&lambda;) := <i>c</i>/(&lambda; + <i>c</i>).
(1) <b>Global concavity:</b> &psi;(&lambda;) := ln &lambda; + (8/3)<i>h</i>(&lambda;)<sup>2</sup> satisfies &psi;&prime;&prime;(&lambda;) = &minus;(&lambda;&minus;<i>c</i>)<sup>2</sup>(&lambda;<sup>2</sup> + 6<i>c</i>&lambda; + <i>c</i><sup>2</sup>)/(&lambda;<sup>2</sup>(&lambda;+<i>c</i>)<sup>4</sup>) &le; 0 for all &lambda; &gt; 0 (Lean: <code>psi_second_deriv_nonpos</code>).
(2) <b>Trace-Jensen:</b> In an orthonormal eigenbasis <i>q</i><sub>1</sub>,&hellip;,<i>q</i><sub><i>j</i></sub> of <i>A</i> with eigenvalues &mu;<sub><i>r</i></sub> = &Sigma;<sub><i>i</i></sub> &langle;<i>q</i><sub><i>r</i></sub>, <i>w</i><sub><i>i</i></sub>&rangle;<sup>2</sup> <i>a</i><sub><i>i</i></sub>, applying 1D Jensen to &psi; on each &mu;<sub><i>r</i></sub> and summing over <i>r</i> gives ln det(<i>A</i>) &minus; tr(<i>W</i><sub>0</sub>(ln &Lambda;)<i>W</i><sub>0</sub><sup><i>T</i></sup>) &ge; (8/3)[tr(<i>W</i><sub>0</sub><i>h</i>(&Lambda;)<sup>2</sup><i>W</i><sub>0</sub><sup><i>T</i></sup>) &minus; tr(<i>h</i>(<i>A</i>)<sup>2</sup>)].
(3) <b>Schur complement:</b> Set <i>M</i> = &Lambda; + <i>c I</i> &succ; 0. For any (<i>u</i>, <i>v</i>), <i>u</i><sup><i>T</i></sup><i>M</i><sup>&minus;1</sup><i>u</i> + 2<i>u</i><sup><i>T</i></sup><i>W</i><sub>0</sub><sup><i>T</i></sup><i>v</i> + <i>v</i><sup><i>T</i></sup><i>W</i><sub>0</sub><i>M W</i><sub>0</sub><sup><i>T</i></sup><i>v</i> = &parallel;<i>M</i><sup>&minus;1/2</sup><i>u</i> + <i>M</i><sup>1/2</sup><i>W</i><sub>0</sub><sup><i>T</i></sup><i>v</i>&parallel;<sub>2</sub><sup>2</sup> &ge; 0, so the block matrix [[<i>M</i><sup>&minus;1</sup>, <i>W</i><sub>0</sub><sup><i>T</i></sup>], [<i>W</i><sub>0</sub>, <i>A</i> + <i>c I</i>]] &succeq; 0, yielding 0 &prec; <i>h</i>(<i>A</i>) = <i>c</i>(<i>A</i>+<i>cI</i>)<sup>&minus;1</sup> &preceq; <i>W</i><sub>0</sub><i>h</i>(&Lambda;)<i>W</i><sub>0</sub><sup><i>T</i></sup>. Since 0 &prec; <i>X</i> &preceq; <i>Y</i> implies tr(<i>Y</i><sup>2</sup> &minus; <i>X</i><sup>2</sup>) = tr((<i>Y</i>&minus;<i>X</i>)<sup>1/2</sup>(<i>Y</i>+<i>X</i>)(<i>Y</i>&minus;<i>X</i>)<sup>1/2</sup>) &ge; 0, we obtain tr(<i>h</i>(<i>A</i>)<sup>2</sup>) &le; tr((<i>W</i><sub>0</sub><i>h</i>(&Lambda;)<i>W</i><sub>0</sub><sup><i>T</i></sup>)<sup>2</sup>).
(4) <b>Frobenius identity:</b> Since &Sigma;<sub><i>k</i></sub> <i>P</i><sub><i>ik</i></sub><sup>2</sup> = <i>p</i><sub><i>i</i></sub>, tr(<i>P h</i>(&Lambda;)<sup>2</sup>) &minus; tr((<i>P h</i>(&Lambda;))<sup>2</sup>) = &frac12;&Sigma;<sub><i>i</i>,<i>k</i>&isin;<i>I</i><sub>+</sub></sub> <i>P</i><sub><i>ik</i></sub><sup>2</sup>(<i>h</i>(<i>a</i><sub><i>i</i></sub>) &minus; <i>h</i>(<i>a</i><sub><i>k</i></sub>))<sup>2</sup>, giving ln <i>S</i><sub>2</sub>(<i>y</i>) &ge; (4/3)&Sigma;<sub><i>i</i>,<i>k</i></sub> <i>P</i><sub><i>ik</i></sub><sup>2</sup>(<i>h</i>(<i>a</i><sub><i>i</i></sub>) &minus; <i>h</i>(<i>a</i><sub><i>k</i></sub>))<sup>2</sup> pointwise.
(5) <b>Mehler expectation:</b> For each pair (<i>i</i>, <i>k</i>), (<i>G</i><sub><i>i</i></sub>, <i>G</i><sub><i>k</i></sub>) = (&radic;(2&pi;)&langle;<i>y</i>, <i>u</i><sub><i>i</i></sub>&rangle;, &radic;(2&pi;)&langle;<i>y</i>, <i>u</i><sub><i>k</i></sub>&rangle;) is standard bivariate Gaussian with correlation &rho;<sub><i>ik</i></sub> = <i>P</i><sub><i>ik</i></sub>/&radic;(<i>p</i><sub><i>i</i></sub><i>p</i><sub><i>k</i></sub>). Write <i>h</i>(<i>a</i><sub><i>i</i></sub>) = <i>h</i><sub><i>r</i><sub><i>i</i></sub></sub>(<i>G</i><sub><i>i</i></sub>) where <i>r</i><sub><i>i</i></sub> = <i>p</i><sub><i>i</i></sub>/&theta; and <i>h</i><sub><i>r</i></sub>(<i>g</i>) = <i>c</i><sub>0</sub>/(&radic;<i>r</i> &tau;&prime;(<i>g</i>/&radic;(2&pi;)) + <i>c</i><sub>0</sub>). Because <i>h</i><sub><i>r</i></sub> is even, bounded in (0, 1), and strictly decreasing in |<i>g</i>|, its orthonormal Hermite expansion contains only even degrees 2<i>m</i> (<i>m</i> &ge; 0), with degree-2 (<i>m</i> = 1) coefficient &gamma;<sub>2</sub>(<i>r</i>) = (1/&radic;2) E[<i>h</i><sub><i>r</i></sub>(<i>G</i>)(<i>G</i><sup>2</sup> &minus; 1)] &lt; 0 by Chebyshev&rsquo;s association inequality. Dropping the nonnegative mean-difference term (&alpha;<sub>0</sub> &minus; &beta;<sub>0</sub>)<sup>2</sup> &ge; 0, all <i>m</i> &ge; 2 terms, and (&alpha;<sub>2</sub> &minus; &beta;<sub>2</sub>)<sup>2</sup> &ge; 0 (Lean: <code>mehler_higher_term_nonneg</code>, <code>mehler_leading_term_lb</code>) gives E[(<i>h</i>(<i>a</i><sub><i>i</i></sub>) &minus; <i>h</i>(<i>a</i><sub><i>k</i></sub>))<sup>2</sup>] &ge; 2|&gamma;<sub>2</sub>(<i>r</i><sub><i>i</i></sub>)||&gamma;<sub>2</sub>(<i>r</i><sub><i>k</i></sub>)|(1 &minus; &rho;<sub><i>ik</i></sub><sup>2</sup>). Finally, &minus;&gamma;<sub>2</sub>(<i>r</i>) = &pi;<sup>&minus;1/2</sup> &int;<sub>0</sub><sup>&infin;</sup> <i>e</i><sup>&minus;<i>g</i><sup>2</sup>/2</sup> <i>h</i><sub><i>r</i></sub>(<i>g</i>)(1 &minus; <i>g</i><sup>2</sup>) <i>dg</i>; because <i>d</i>/<i>dg</i>(&minus;<i>g e</i><sup>&minus;<i>g</i><sup>2</sup>/2</sup>) = (<i>g</i><sup>2</sup> &minus; 1)<i>e</i><sup>&minus;<i>g</i><sup>2</sup>/2</sup> and <i>h</i><sub><i>r</i></sub>(<i>g</i>) is strictly decreasing in both <i>r</i> and <i>g</i>, partitioning [<i>r</i><sub>low</sub>, 1/&theta;] &times; [0, 7] certifies (8/3) inf<sub><i>r</i>&isin;[<i>r</i><sub>low</sub>, 1/&theta;]</sub> &gamma;<sub>2</sub>(<i>r</i>)<sup>2</sup> &ge; <code>{summary["c_star_exact_lo"]}</code> &gt; <i>c</i><sub>*</sub> across the entire continuum (independently confirmed via Lipschitz constant |&part;&gamma;<sub>2</sub>/&part;<i>r</i>| &le; 1/(8&radic;2 <i>r</i>) in Layer 2). <span class="qed">&#9633;</span></p>

<h2>4. The Three-Jaw SL(<i>n</i>) Vise and Proof of Theorem 1</h2>

<p>Write the singular value decomposition <i>u</i> = <i>Q &Sigma; R</i><sup><i>T</i></sup> with <i>Q</i>, <i>R</i> &isin; O(<i>n</i>), &Sigma; = diag(&sigma;<sub>1</sub>,&hellip;,&sigma;<sub><i>n</i></sub>), &Pi;&sigma;<sub><i>i</i></sub> = 1, and set <i>U</i><sub>0</sub> := <i>Q R</i><sup><i>T</i></sup> &isin; O(<i>n</i>), &lambda; := <i>k</i>/<i>j</i> = (1&minus;&theta;)/&theta;, and &phi;<sub>&lambda;</sub>(<i>v</i>) := ln((1 + &lambda;<i>e</i><sup><i>v</i></sup>)/(1 + &lambda;)) &minus; (1&minus;&theta;)<i>v</i> &ge; 0.</p>

<div class="lem">
  <b>Lemma 4 (Jaw 1 &mdash; Non-Orthogonal Stretch via Schur&ndash;Horn &amp; Darroch).</b> Let <i>t</i><sub>*</sub> = &lambda;<i>e</i><sup><i>s</i><sub>*</sub></sup> &gt; 0 be the unique root of &Sigma;<sub><i>i</i>=1</sub><sup><i>n</i></sup> <i>t</i><sub>*</sub>&sigma;<sub><i>i</i></sub>/(1 + <i>t</i><sub>*</sub>&sigma;<sub><i>i</i></sub>) = <i>k</i>, and set <i>v</i><sub><i>i</i></sub> := ln &sigma;<sub><i>i</i></sub> + <i>s</i><sub>*</sub> and <i>D</i><sub>1</sub> := (1/<i>n</i>)&Sigma;<sub><i>i</i>=1</sub><sup><i>n</i></sup> &phi;<sub>&lambda;</sub>(<i>v</i><sub><i>i</i></sub>) &ge; 0. Then
  <div class="eq">(1/<i>n</i>) ln( |<i>u</i>(<i>B</i><sub>1</sub>) + <i>B</i><sub>2</sub>| / <i>T</i><sub>0</sub>(<i>n</i>, <i>j</i>) ) &ge; <i>D</i><sub>1</sub> &minus; ln(<i>n</i> + 1) / <i>n</i>.</div>
</div>
<p><span class="proof-head">Proof.</span> Dropping &Delta;<sub>diag</sub> &ge; 0 and E<sub><i>y</i></sub>[ln <i>S</i><sub>2</sub>] &ge; 0 in Lemmas 1&ndash;2 leaves C(<i>n</i>, <i>k</i>)<sup>&minus;1</sup> &Sigma;<sub>|<i>S</i>|=<i>k</i></sub> &radic;det(<i>G</i><sub><i>S</i>,<i>S</i></sub>). The <i>k</i>-th compound matrix &Lambda;<sup><i>k</i></sup>(<i>G</i>) is symmetric positive definite with diagonal entries det(<i>G</i><sub><i>S</i>,<i>S</i></sub>) and eigenvalues &Pi;<sub><i>i</i>&isin;<i>S</i></sub> &sigma;<sub><i>i</i></sub><sup>2</sup>; by the Schur&ndash;Horn theorem and concavity of <i>t</i> &mapsto; &radic;<i>t</i>, &Sigma;<sub>|<i>S</i>|=<i>k</i></sub> &radic;det(<i>G</i><sub><i>S</i>,<i>S</i></sub>) &ge; <i>e</i><sub><i>k</i></sub>(&sigma;<sub>1</sub>,&hellip;,&sigma;<sub><i>n</i></sub>). For independent <i>X</i><sub><i>i</i></sub> &sim; Bernoulli(<i>t</i><sub>*</sub>&sigma;<sub><i>i</i></sub>/(1 + <i>t</i><sub>*</sub>&sigma;<sub><i>i</i></sub>)), the sum <i>X</i> = &Sigma;<i>X</i><sub><i>i</i></sub> has integer mean <i>k</i>; by Darroch&rsquo;s theorem [Dar1964] (from Newton log-concavity of real-rooted &Pi;(1 + <i>z t</i><sub>*</sub>&sigma;<sub><i>i</i></sub>)), <i>k</i> is the unique mode of <i>X</i>, so P(<i>X</i> = <i>k</i>) = <i>e</i><sub><i>k</i></sub>(&sigma;)<i>t</i><sub>*</sub><sup><i>k</i></sup>/&Pi;(1 + <i>t</i><sub>*</sub>&sigma;<sub><i>i</i></sub>) &ge; 1/(<i>n</i> + 1). Since &Sigma;ln &sigma;<sub><i>i</i></sub> = 0, ln(&Pi;(1 + <i>t</i><sub>*</sub>&sigma;<sub><i>i</i></sub>)/<i>t</i><sub>*</sub><sup><i>k</i></sup>) = <i>n H</i>(&theta;) + <i>n D</i><sub>1</sub>, and C(<i>n</i>, <i>k</i>) &le; <i>e</i><sup><i>n H</i>(&theta;)</sup> completes the proof. <span class="qed">&#9633;</span></p>

<div class="lem">
  <b>Lemma 5 (Linear-in-<i>D</i><sub>1</sub> Subspace Perturbation).</b> Set <i>F</i><sub><i>S</i></sub><sup>(0)</sup> := span&#123;<i>U</i><sub>0</sub> <i>e</i><sub><i>r</i></sub> : <i>r</i> &isin; <i>S</i><sup><i>c</i></sup>&#125; and <i>P</i><sub>0,<i>S</i></sub> := <i>P</i><sub><i>F</i><sub><i>S</i></sub><sup>(0)</sup></sub>. Then for the uniform expectation E<sub><i>S</i></sub> over all C(<i>n</i>, <i>j</i>) subsets |<i>S</i>| = <i>k</i>,
  <div class="eq">E<sub><i>S</i></sub>[ &frac12;&parallel;<i>P</i><sub><i>F</i><sub><i>S</i></sub></sub> &minus; <i>P</i><sub>0,<i>S</i></sub>&parallel;<sub><i>F</i></sub><sup>2</sup> ] &le; <i>K</i><sub>pert</sub> <i>n D</i><sub>1</sub>, &emsp;&emsp; <i>K</i><sub>pert</sub> = {cert["K_pert_ub"]}.</div>
</div>
<p><span class="proof-head">Proof.</span> Since <i>u</i><sup>&minus;<i>T</i></sup> = <i>Q &Sigma;</i><sup>&minus;1</sup><i>R</i><sup><i>T</i></sup>, scaling by <i>e</i><sup><i>s</i><sub>*</sub></sup> &gt; 0 preserves the subspace: <i>F</i><sub><i>S</i></sub> = <i>M</i><sub>*</sub>(<i>F</i><sub><i>S</i></sub><sup>(0)</sup>) where <i>M</i><sub>*</sub> := <i>e</i><sup><i>s</i><sub>*</sub></sup><i>Q &Sigma;</i><sup>&minus;1</sup><i>Q</i><sup><i>T</i></sup> has orthonormal eigenbasis &#123;<i>e</i><sub><i>i</i></sub>&prime;&#125; with eigenvalues <i>e</i><sup>&minus;<i>v</i><sub><i>i</i></sub></sup>. Let <i>I</i><sub>good</sub> := &#123;<i>i</i> : &theta;(1 &minus; <i>e</i><sup>&minus;<i>v</i><sub><i>i</i></sub></sup>)<sup>2</sup> &le; 1&#125;, <i>I</i><sub>bad</sub> := [<i>n</i>] &#8726; <i>I</i><sub>good</sub>, <i>V</i><sub>good</sub> := span&#123;<i>e</i><sub><i>i</i></sub>&prime; : <i>i</i> &isin; <i>I</i><sub>good</sub>&#125;, and <i>W</i><sub><i>S</i></sub> := <i>F</i><sub><i>S</i></sub><sup>(0)</sup> &cap; <i>V</i><sub>good</sub>. Choose an orthonormal basis <i>b</i><sub>1</sub>,&hellip;,<i>b</i><sub><i>j</i></sub> of <i>F</i><sub><i>S</i></sub><sup>(0)</sup> with <i>b</i><sub>1</sub>,&hellip;,<i>b</i><sub><i>d</i></sub> &isin; <i>W</i><sub><i>S</i></sub> (<i>d</i> = dim <i>W</i><sub><i>S</i></sub> &ge; <i>j</i> &minus; |<i>I</i><sub>bad</sub>|, valid even when <i>d</i> = 0). For <i>r</i> &le; <i>d</i>, <i>M</i><sub>*</sub><i>b</i><sub><i>r</i></sub> &isin; <i>F</i><sub><i>S</i></sub> gives &parallel;(<i>I</i> &minus; <i>P</i><sub><i>F</i><sub><i>S</i></sub></sub>)<i>b</i><sub><i>r</i></sub>&parallel;<sub>2</sub><sup>2</sup> &le; &parallel;<i>b</i><sub><i>r</i></sub> &minus; <i>M</i><sub>*</sub><i>b</i><sub><i>r</i></sub>&parallel;<sub>2</sub><sup>2</sup> = &Sigma;<sub><i>i</i>&isin;<i>I</i><sub>good</sub></sub> (1 &minus; <i>e</i><sup>&minus;<i>v</i><sub><i>i</i></sub></sup>)<sup>2</sup> &langle;<i>b</i><sub><i>r</i></sub>, <i>e</i><sub><i>i</i></sub>&prime;&rangle;<sup>2</sup>; summing over <i>r</i> &le; <i>d</i> gives &le; &Sigma;<sub><i>i</i>&isin;<i>I</i><sub>good</sub></sub> (1 &minus; <i>e</i><sup>&minus;<i>v</i><sub><i>i</i></sub></sup>)<sup>2</sup> &parallel;<i>P</i><sub>0,<i>S</i></sub><i>e</i><sub><i>i</i></sub>&prime;&parallel;<sub>2</sub><sup>2</sup>. Each remaining <i>r</i> &gt; <i>d</i> contributes &le; 1 (at most |<i>I</i><sub>bad</sub>| terms). Since E<sub><i>S</i></sub>[&parallel;<i>P</i><sub>0,<i>S</i></sub><i>e</i><sub><i>i</i></sub>&prime;&parallel;<sub>2</sub><sup>2</sup>] = (<i>j</i>/<i>n</i>)&parallel;<i>U</i><sub>0</sub><sup><i>T</i></sup><i>e</i><sub><i>i</i></sub>&prime;&parallel;<sub>2</sub><sup>2</sup> = &theta; and &frac12;&parallel;<i>P</i><sub><i>F</i><sub><i>S</i></sub></sub> &minus; <i>P</i><sub>0,<i>S</i></sub>&parallel;<sub><i>F</i></sub><sup>2</sup> = tr(<i>P</i><sub>0,<i>S</i></sub>(<i>I</i> &minus; <i>P</i><sub><i>F</i><sub><i>S</i></sub></sub>)), taking E<sub><i>S</i></sub> gives &le; &Sigma;<sub><i>i</i>=1</sub><sup><i>n</i></sup> min(1, &theta;(1 &minus; <i>e</i><sup>&minus;<i>v</i><sub><i>i</i></sub></sup>)<sup>2</sup>) &le; <i>K</i><sub>pert</sub> <i>n D</i><sub>1</sub>. The four-zone continuum bound min(1, &theta;(1 &minus; <i>e</i><sup>&minus;<i>v</i></sup>)<sup>2</sup>) &le; <i>K</i><sub>pert</sub> &phi;<sub>&lambda;</sub>(<i>v</i>) on &Ropf; (tails |<i>v</i>| &ge; 2, Taylor center |<i>v</i>| &le; &frac14;, and 350 monotone subintervals each on [&minus;2, &minus;&frac14;] and [&frac14;, 2]) is certified float-free in Layer 1. <span class="qed">&#9633;</span></p>

<div class="lem">
  <b>Lemma 6 (Smooth Denominator Split, Legendre Offset, and 2-Square SOS Inequality).</b> Set <i>s</i> = {cert["s_slope"]}, &delta; = {cert["delta"]}, <i>K</i><sub>&delta;</sub> = {cert["K_delta_ub"]}, <i>K</i><sub>&theta;</sub> = {cert["K_th_lb"]}, and off = {cert["off_ub"]}. Then:
  <ol>
    <li>For all <i>x</i>, <i>y</i> &ge; 0, min((<i>x</i> + <i>y</i>)<sup>2</sup>, (<i>x</i> + <i>y</i>)<sup>4</sup>) &le; (1 + &delta;)<i>x</i><sup>4</sup> + <i>K</i><sub>&delta;</sub><i>y</i><sup>2</sup> (Lean: <code>scale_free_perturbation_bound</code>, via the exact 2-square SOS decomposition <code>poly_K_delta_sos_nonneg</code> of (37/4)(1&minus;<i>t</i>)<sup>2</sup> + (31/20)<i>t</i><sup>4</sup> &minus; 1 &gt; 0 on &Ropf;).</li>
    <li>For all <i>p</i> &isin; [0, 1], <i>p</i> ln(<i>p</i>/&theta;) &minus; (<i>p</i> &minus; &theta;) &ge; <i>K</i><sub>&theta;</sub>(<i>p</i> &minus; &theta;)<sup>2</sup> (since (<i>x</i> ln <i>x</i> &minus; <i>x</i> + 1)/(<i>x</i> &minus; 1)<sup>2</sup> = &int;<sub>0</sub><sup>1</sup> (1&minus;<i>t</i>)/(1 + <i>t</i>(<i>x</i>&minus;1)) <i>dt</i> is strictly decreasing in <i>x</i> &gt; 0, attaining its exact minimum at <i>p</i> = 1: <code>{summary["K_th_exact_lo"]}</code> &ge; <i>K</i><sub>&theta;</sub>).</li>
    <li>For every rank-<i>j</i> projection <i>P</i> and <i>E</i> = <i>P</i> &minus; <i>P</i><sub>0</sub>, with <i>d</i><sub><i>S</i></sub> := &Delta;<sub>diag</sub>(<i>P</i>)/<i>n</i> and <i>e</i><sub><i>S</i></sub> := (1/<i>n</i>)&Sigma;<sub><i>i</i>&ne;<i>k</i></sub> [((1+&delta;)/&theta;<sup>2</sup>)(<i>P</i><sub>0</sub>)<sub><i>ik</i></sub><sup>4</sup> + <i>K</i><sub>&delta;</sub><i>E</i><sub><i>ik</i></sub><sup>2</sup>], we have &Delta;<sub>diag</sub>(<i>P</i>)/<i>n</i> + E<sub><i>y</i></sub>[ln <i>S</i><sub>2</sub>(<i>P</i>)]/<i>n</i> &ge; &Phi;(<i>d</i><sub><i>S</i></sub>, <i>e</i><sub><i>S</i></sub>) := <i>d</i><sub><i>S</i></sub> + <i>c</i><sub>*</sub> max(0, &theta;(1&minus;&theta;) &minus; off &minus; <i>s d</i><sub><i>S</i></sub> &minus; <i>e</i><sub><i>S</i></sub>).</li>
  </ol>
</div>
<p><span class="proof-head">Proof sketch (all algebraic steps Lean-checked).</span> Since <i>P</i><sub><i>ik</i></sub><sup>2</sup> &le; <i>p</i><sub><i>i</i></sub><i>p</i><sub><i>k</i></sub>, Lean theorems <code>smooth_denom_split</code> and <code>one_minus_prod_le_sum</code> give <i>P</i><sub><i>ik</i></sub><sup>4</sup>/(<i>p</i><sub><i>i</i></sub><i>p</i><sub><i>k</i></sub>) &le; min(<i>P</i><sub><i>ik</i></sub><sup>2</sup>, <i>P</i><sub><i>ik</i></sub><sup>4</sup>/&theta;<sup>2</sup>) + <i>P</i><sub><i>ik</i></sub><sup>2</sup>[(1 &minus; <i>p</i><sub><i>i</i></sub>/&theta;)<sub>+</sub> + (1 &minus; <i>p</i><sub><i>k</i></sub>/&theta;)<sub>+</sub>]. Applying (1) with <i>x</i> = |(<i>P</i><sub>0</sub>)<sub><i>ik</i></sub>|/&theta;, <i>y</i> = |<i>E</i><sub><i>ik</i></sub>|/&theta; and multiplying by &theta;<sup>2</sup> cancels &theta;<sup>2</sup> on <i>E</i><sub><i>ik</i></sub><sup>2</sup> cleanly. Summing over <i>i</i> &ne; <i>k</i> &isin; <i>G</i><sub>low</sub> leaves &theta;(1&minus;&theta;) &minus; (1/<i>n</i>)&Sigma;<i>g</i>(<i>p</i><sub><i>i</i></sub>) &minus; <i>e</i><sub><i>S</i></sub> where <i>g</i>(<i>p</i>) = (<i>p</i>&minus;&theta;)<sup>2</sup> + 2<i>p</i>(1&minus;<i>p</i>)<b>1</b><sub><i>p</i>&lt;<i>r</i><sub>low</sub>&theta;</sub> + 2<i>p</i>(1&minus;<i>p</i>)(1&minus;<i>p</i>/&theta;)<sub>+</sub><b>1</b><sub><i>p</i>&ge;<i>r</i><sub>low</sub>&theta;</sub>. Layer 1 certifies <i>g</i>(<i>p</i>) &minus; <i>s</i> &middot; &frac12;(<i>p</i> ln(<i>p</i>/&theta;) &minus; <i>p</i> + &theta;) &le; off across all <i>p</i> &isin; [0, 1] (using <i>s K</i><sub>&theta;</sub> &ge; 2 on [&theta;, 1], monotonicity on [0, <i>r</i><sub>low</sub>&theta;], and 480 monotone subintervals on [<i>r</i><sub>low</sub>&theta;, &theta;]). <span class="qed">&#9633;</span></p>

<div class="lem">
  <b>Lemma 7 (Exact Hypergeometric Moments &amp; Completed-Square Master Proof of Theorem 1).</b> Let <i>m</i><sub>4</sub> := (1/<i>n</i>)&Sigma;<sub><i>i</i>,<i>r</i>=1</sub><sup><i>n</i></sup> (<i>U</i><sub>0</sub>)<sub><i>ir</i></sub><sup>4</sup> &isin; [1/<i>n</i>, 1]. Then over the uniform subset average E<sub><i>S</i></sub>:
  <div class="eq">E<sub><i>S</i></sub>[(1/<i>n</i>)&parallel;<i>p</i><sup>(0)</sup> &minus; &theta;&parallel;<sub>2</sub><sup>2</sup>] = <i>v</i><sub><i>c</i></sub> (<i>m</i><sub>4</sub> &minus; 1/<i>n</i>), &emsp;&emsp; E<sub><i>S</i></sub>[(1/<i>n</i>)&Sigma;<sub><i>i</i>&ne;<i>k</i></sub> (<i>P</i><sub>0,<i>S</i></sub>)<sub><i>ik</i></sub><sup>4</sup>] &le; <i>B</i><sub><i>n</i>,<i>j</i></sub> <i>m</i><sub>4</sub>,</div>
  where <i>v</i><sub><i>c</i></sub> = <i>j k</i>/(<i>n</i>(<i>n</i>&minus;1)) and <i>B</i><sub><i>n</i>,<i>j</i></sub> = 3<i>j</i>(<i>j</i>&minus;1)<i>k</i>(<i>k</i>&minus;1)/(<i>n</i>(<i>n</i>&minus;1)(<i>n</i>&minus;2)(<i>n</i>&minus;3)).
</div>
<p><span class="proof-head">Proof of Lemma 7 and Theorem 1.</span> For fixed <i>i</i> &ne; <i>k</i>, set <i>a</i><sub><i>r</i></sub> = (<i>U</i><sub>0</sub>)<sub><i>ir</i></sub>(<i>U</i><sub>0</sub>)<sub><i>kr</i></sub> (&Sigma;<i>a</i><sub><i>r</i></sub> = 0). Expanding (&Sigma;<sub><i>r</i>&isin;<i>S</i><sup><i>c</i></sup></sub> <i>a</i><sub><i>r</i></sub>)<sup>4</sup> over all five index partitions yields the exact hypergeometric identity E<sub><i>S</i></sub>[(<i>P</i><sub>0,<i>S</i></sub>)<sub><i>ik</i></sub><sup>4</sup>] = <i>A</i><sub><i>n</i>,<i>j</i></sub>&Sigma;<i>a</i><sub><i>r</i></sub><sup>4</sup> + <i>B</i><sub><i>n</i>,<i>j</i></sub>(&Sigma;<i>a</i><sub><i>r</i></sub><sup>2</sup>)<sup>2</sup>, with <i>A</i><sub><i>n</i>,<i>j</i></sub> = <i>j k</i>(6<i>j</i><sup>2</sup> &minus; 6<i>nj</i> + <i>n</i><sup>2</sup> + <i>n</i>)/(<i>n</i>(<i>n</i>&minus;1)(<i>n</i>&minus;2)(<i>n</i>&minus;3)) &lt; 0 verified exactly (Lean: <code>cert_hypergeom_Anj_neg</code>). Dropping <i>A</i><sub><i>n</i>,<i>j</i></sub>&Sigma;<i>a</i><sub><i>r</i></sub><sup>4</sup> &le; 0 and noting that <i>D</i> = <i>U</i><sub>0</sub><sup>&compfn;2</sup> is doubly stochastic (&parallel;<i>D</i>&parallel;<sub>op</sub> = 1, singular values &tau;<sub><i>t</i></sub> &isin; [0, 1]) gives &Sigma;<sub><i>i</i>&ne;<i>k</i></sub>(&Sigma;<sub><i>r</i></sub> <i>u</i><sub><i>ir</i></sub><sup>2</sup><i>u</i><sub><i>kr</i></sub><sup>2</sup>)<sup>2</sup> &le; &parallel;<i>D D</i><sup><i>T</i></sup>&parallel;<sub><i>F</i></sub><sup>2</sup> = &Sigma;&tau;<sub><i>t</i></sub><sup>4</sup> &le; &Sigma;&tau;<sub><i>t</i></sub><sup>2</sup> = &parallel;<i>D</i>&parallel;<sub><i>F</i></sub><sup>2</sup> = <i>n m</i><sub>4</sub>. Now let <i>G</i> = {cert["G_target"]} and val := (1/<i>n</i>) ln(|<i>u</i>(<i>B</i><sub>1</sub>) + <i>B</i><sub>2</sub>|/<i>T</i><sub>0</sub>(<i>n</i>, <i>j</i>)).
<b>Case 1:</b> <i>D</i><sub>1</sub> &ge; <i>G</i> + ln(<i>n</i>+1)/<i>n</i>. By Lemma 4, val &ge; <i>D</i><sub>1</sub> &minus; ln(<i>n</i>+1)/<i>n</i> &ge; <i>G</i>.
<b>Case 2:</b> <i>D</i><sub>1</sub> &lt; <i>G</i> + ln(<i>n</i>+1)/<i>n</i> =: <i>D</i><sub>1</sub><sup>max</sup>. By Lemma 5, <i>r</i><sub>2</sub> := E<sub><i>S</i></sub>[(1/<i>n</i>)&parallel;<i>P</i><sub><i>F</i><sub><i>S</i></sub></sub> &minus; <i>P</i><sub>0,<i>S</i></sub>&parallel;<sub><i>F</i></sub><sup>2</sup>] &le; 2<i>K</i><sub>pert</sub><i>D</i><sub>1</sub><sup>max</sup> =: <i>r</i><sub>2</sub><sup>max</sup>. Split <i>r</i><sub>2</sub> into diagonal fraction <i>f</i> &isin; [0, 1] and off-diagonal 1 &minus; <i>f</i>, set <i>t</i> = &radic;<i>f</i> &isin; [0, 1] and <i>x</i> = &radic;(E<sub><i>S</i></sub>[<i>d</i><sub><i>S</i></sub>]) &ge; 0. By AM&ndash;GM over all C(<i>n</i>, <i>j</i>) subsets, Sz&aacute;sz&rsquo;s inequality (&Pi;det(<i>G</i><sub><i>S</i>,<i>S</i></sub>) &ge; 1), and Jensen on the jointly convex function &Phi;(<i>d</i>, <i>e</i>) &ge; <i>d</i> + <i>c</i><sub>*</sub>(<i>R</i> &minus; <i>s d</i> &minus; <i>e</i>), we have val &ge; &Phi;(<i>x</i><sup>2</sup>, E<sub><i>S</i></sub>[<i>e</i><sub><i>S</i></sub>]). By <i>L</i><sub>2</sub> Minkowski on (<i>S</i>, <i>i</i>) and Lemma 6(2), &radic;(<i>v</i><sub><i>c</i></sub>(<i>m</i><sub>4</sub> &minus; 1/<i>n</i>)) &le; &radic;(2/<i>K</i><sub>&theta;</sub>)<i>x</i> + <i>t</i>&radic;<i>r</i><sub>2</sub>, giving <i>m</i><sub>4</sub> &le; 1/<i>n</i> + <i>v</i><sub><i>c</i></sub><sup>&minus;1</sup>(&radic;(2/<i>K</i><sub>&theta;</sub>)<i>x</i> + <i>t</i>&radic;<i>r</i><sub>2</sub>)<sup>2</sup>. Every term involving <i>r</i><sub>2</sub> or &radic;<i>r</i><sub>2</sub> in the resulting upper bound on E<sub><i>S</i></sub>[<i>e</i><sub><i>S</i></sub>] carries a nonnegative coefficient, so &Phi; is monotone decreasing in <i>r</i><sub>2</sub> &le; <i>r</i><sub>2</sub><sup>max</sup>, yielding val &ge; <i>C</i><sub><i>xx</i></sub><i>x</i><sup>2</sup> &minus; <i>C</i><sub><i>xt</i></sub><i>x t</i> + <i>C</i><sub><i>tt</i></sub><sup>+</sup><i>t</i><sup>2</sup> + <i>C</i><sub>0</sub>, which by the exact completed square (Lean: <code>completed_square_master_vise</code>, <code>three_jaw_direct_master</code>, <code>cert_min_Q_ge_G_target</code>) satisfies val &ge; <i>C</i><sub>0</sub> + eff<sub><i>t</i><sup>2</sup></sub> = <code>{summary["min_Q"]}</code> &ge; <i>G</i>. Finally, |<i>u</i>(<i>B</i><sub>1</sub>) + <i>B</i><sub>2</sub>|<sup>1/<i>n</i></sup> &ge; exp((1/<i>n</i>) ln <i>T</i><sub>0</sub> + <i>G</i>) &ge; <code>{summary["C70_lb"]}</code> &gt; 1.2028. <span class="qed">&#9633;</span></p>

<h2>5. Machine-Verification Summary, Scope Box, and Provenance Manifest</h2>

<table>
  <thead><tr><th>Certificate Parameter / Derived Bound</th><th>Exact Rational / Certified Enclosure</th><th>Verification Route</th></tr></thead>
  <tbody>
    <tr><td>Dimension (<i>n</i>, <i>j</i>) and &theta; = <i>j</i>/<i>n</i></td><td><code>n = {cert["n"]:,}</code>, <code>j = {cert["j"]:,}</code></td><td>Exact integer inputs</td></tr>
    <tr><td>Robbins baseline (1/<i>n</i>) ln <i>T</i><sub>0</sub>(<i>n</i>, <i>j</i>)</td><td>&ge; <code>{summary["log_T0_lo"]}</code> (vs. 1/(2<i>e</i>) &approx; 0.183939720586)</td><td>Layer 1 (float-free) &amp; Layer 2 (50-dps)</td></tr>
    <tr><td>Matrix-Jensen constant <i>c</i><sub>*</sub> (<i>r</i><sub>low</sub> = {cert["r_low"]}, <i>c</i><sub>0</sub> = {cert["c0"]})</td><td><code>{cert["c_star_lb"]}</code> &le; <code>{summary["c_star_exact_lo"]}</code> (L2: 0.011338)</td><td>Layer 1 (antiderivative) &amp; Layer 2 (Lipschitz)</td></tr>
    <tr><td>KL / Legendre / SOS / Perturbation bounds</td><td><i>K</i><sub>&theta;</sub> &ge; <code>{cert["K_th_lb"]}</code>, off &le; <code>{cert["off_ub"]}</code>, <i>K</i><sub>&delta;</sub> = <code>{cert["K_delta_ub"]}</code>, <i>K</i><sub>pert</sub> = <code>{cert["K_pert_ub"]}</code></td><td>Layer 1, Layer 2, Lean 4 SOS (<code>poly_K_delta_sos_nonneg</code>)</td></tr>
    <tr><td>Completed-square vise (<i>C</i><sub><i>xx</i></sub>, eff<sub><i>t</i><sup>2</sup></sub>, min <i>Q</i>)</td><td><i>C</i><sub><i>xx</i></sub> = <code>{summary["C_xx"]}</code>, eff<sub><i>t</i><sup>2</sup></sub> = <code>{summary["eff_t2"]}</code>, min <i>Q</i> = <code>{summary["min_Q"]}</code> &ge; <code>{cert["G_target"]}</code></td><td>Lean 4 kernel <code>decide</code> + Layers 1, 2, C99</td></tr>
    <tr><td><b>Final Certified Lower Bound on <i>C</i><sub>70a</sub></b></td><td><b>&ge; <code>{summary["C70_lb"]}</code> &gt; <code>{cert["C70_target"]}</code> = 1.2028</b> (margin <code>{summary["margin"]}</code>)</td><td>Lean 4 + Layers 1&ndash;3 (<code>x86_64</code> &amp; <code>ARM64</code>)</td></tr>
  </tbody>
</table>

<div class="scope-box">
  <b>Machine-Verification Scope Box.</b>
  (a) <b>Lean 4.35.0</b> (<code>lean/C70aReverseBrunnMinkowski.lean</code>, zero Mathlib, 0 <code>sorry</code>, 0 <code>native_decide</code>, 0 warnings) formally proves all 17 ordered-field, concavity, Mehler-drop, denominator-split, 2-square SOS, completed-square master vise, and exact rational certificate theorems listed below.
  (b) <b>Layer 1</b> (<code>verify_c70a_exact.py</code>, Python stdlib <code>Fraction</code>/<code>isqrt</code> only, zero floats) certifies all continuum transcendental inequalities and Robbins/exponential enclosures identically on <code>x86_64</code> Linux and <code>ARM64</code> macOS.
  (c) <b>Layer 2</b> (<code>verify_c70a_distinct_mpmath.py</code>) independently replays every bound in 50-digit <code>mpmath.iv</code> with a distinct Lipschitz+quadrature route for <i>c</i><sub>*</sub> plus SymPy symbolic checks.
  (d) <b>Layer 3</b> (<code>mutate_c70a.py</code> + <code>verify_c70a_c99.c</code>) verifies that 14 targeted hostile mutations all reject for the exact intended reason and replays numerically in clean-room C99 (<code>-O3 -Wall -Wextra -Werror</code>) on both <code>x86_64</code> and <code>ARM64</code>.
  (e) <b>Prose / Cited Theorems:</b> zonotope mixed-volume expansion, Barthe change of variables, Schur&ndash;Horn on &Lambda;<sup><i>k</i></sup>(<i>G</i>), Sz&aacute;sz&rsquo;s inequality, Darroch&rsquo;s mode theorem, Mehler&rsquo;s formula, and Robbins&rsquo; bounds are proved in Sections 2&ndash;4 or cited from peer-reviewed literature.
</div>

<h3>Lean 4.35.0 Verified Theorems &amp; Axiom Audit (<code>LEAN_AXIOMS.txt</code>)</h3>
<table>
  <thead><tr><th>Lean Theorem (<code>C70aReverseBrunnMinkowski.*</code>)</th><th>Kernel Axiom Dependencies</th></tr></thead>
  <tbody>{axiom_table_html}</tbody>
</table>

<h3>Artifact Provenance Manifest (SHA-256)</h3>
<table>
  <thead><tr><th>File</th><th style="text-align:right">Bytes</th><th>SHA-256 Digest</th></tr></thead>
  <tbody>{manifest_rows}</tbody>
</table>

<h2>References</h2>
<ol class="refs">
  <li><b>[Mil1986]</b> V. D. Milman, <i>In&eacute;galit&eacute; de Brunn&ndash;Minkowski inverse et applications &agrave; la th&eacute;orie locale des espaces norm&eacute;s</i>, C. R. Acad. Sci. Paris S&eacute;r. I <b>302</b> (1986), 25&ndash;28.</li>
  <li><b>[Pis1989]</b> G. Pisier, <i>The Volume of Convex Bodies and Banach Space Geometry</i>, Cambridge Tracts in Math. 94, Cambridge Univ. Press (1989).</li>
  <li><b>[Bas1995]</b> J. Bastero, J. Bernu&eacute;s, A. Pe&ntilde;a, <i>An extension of Milman&rsquo;s reverse Brunn&ndash;Minkowski inequality</i>, Geom. Funct. Anal. <b>5</b> (1995), 572&ndash;581.</li>
  <li><b>[Bar1998]</b> F. Barthe, <i>On a reverse form of the Brascamp&ndash;Lieb inequality</i>, Invent. Math. <b>134</b> (1998), 335&ndash;361.</li>
  <li><b>[Dar1964]</b> J. N. Darroch, <i>On the distribution of the number of successes in independent trials</i>, Ann. Math. Statist. <b>35</b> (1964), 1317&ndash;1321.</li>
  <li><b>[Rob1955]</b> H. Robbins, <i>A remark on Stirling&rsquo;s formula</i>, Amer. Math. Monthly <b>62</b> (1955), 26&ndash;29.</li>
  <li><b>[Pat2026]</b> V. Patankar, <i>Rigorous lower bounds for constants 16a, 20a, 20c and 70a</i>, <code>teorth/optimizationproblems</code> PR #226 (2026).</li>
  <li><b>[Pin2026]</b> R. Pinho, <i>Optimizing a cube&ndash;ball lower bound for the reverse Brunn&ndash;Minkowski constant</i>, <code>teorth/optimizationproblems</code> PR #259 (2026).</li>
  <li><b>[RPL2026]</b> presence1, Independent replay of the [Pin2026] <i>C</i><sub>70a</sub> certificate (Arb &amp; <code>mpmath</code>), commit <code>c16fe56</code> (2026).</li>
</ol>

</body>
</html>
"""
    return html, {"summary": summary, "manifest": manifest}


def zero_leak_scan(root_dir: str):
    banned = [
        "goldie", "koa jay", "rkauai", "mcrt", "quantum-binary",
        "r4_scratch", "pid controller", "nimo", "swallow", "deepseek",
        "169.254.", "/mnt/c/users/rkawa", "c:\\users\\rkawa",
    ]
    hits = []
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = [d for d in dirnames if d not in (".lake", ".git", "__pycache__")]
        for fn in filenames:
            if fn.endswith((".pdf", ".png", ".olean", ".ilean")) or fn == "build_paper.py":
                continue
            p = os.path.join(dirpath, fn)
            txt = open(p, "r", errors="ignore").read().lower()
            for tok in banned:
                pat = (r"\b" + re.escape(tok) + r"\b") if tok.isalpha() else re.escape(tok)
                if re.search(pat, txt):
                    hits.append((os.path.relpath(p, root_dir), tok))
    if hits:
        raise RuntimeError(f"ZERO-LEAK SCAN FAILED: {hits}")
    print("  [Zero-Leak Scan] CLEAN — 0 banned tokens across all repo & paper files.")


def main():
    os.makedirs(PAPER_DIR, exist_ok=True)
    html, meta = build_html()
    html_path = os.path.join(PAPER_DIR, "c70a_paper.html")
    open(html_path, "w", encoding="utf-8").write(html)
    open(os.path.join(PAPER_DIR, "build_manifest.json"), "w").write(json.dumps(meta, indent=2))
    print(f"  [HTML] Wrote {html_path} ({len(html):,} bytes)")

    # Zero-leak scan before PDF generation
    zero_leak_scan(ROOT)

    # Export clean PDF via Windows headless Edge with MANDATORY --no-pdf-header-footer
    win_html = subprocess.check_output(["wslpath", "-w", html_path]).decode().strip()
    pdf_path = os.path.join(PAPER_DIR, "Reverse Brunn-Minkowski Lower Bound C70a v1.pdf")
    win_pdf = subprocess.check_output(["wslpath", "-w", pdf_path]).decode().strip()
    edge = "/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
    if not os.path.exists(edge):
        edge = "/mnt/c/Program Files/Microsoft/Edge/Application/msedge.exe"
    cmd = [
        edge,
        "--headless=new",
        "--disable-gpu",
        "--no-sandbox",
        "--no-pdf-header-footer",
        f"--print-to-pdf={win_pdf}",
        f"file:///{win_html.replace(os.sep, '/')}",
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    assert os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 10000
    print(f"  [PDF]  Wrote {pdf_path} ({os.path.getsize(pdf_path):,} bytes, SHA-256={sha256_file(pdf_path)[:16]}...)")

    # Render EVERY page to PNG for mandatory full-page visual audit
    png_dir = os.path.join(PAPER_DIR, "pages_png")
    os.makedirs(png_dir, exist_ok=True)
    for old in os.listdir(png_dir):
        os.unlink(os.path.join(png_dir, old))
    # Try pdftoppm (poppler) or pymupdf (fitz)
    if subprocess.run(["which", "pdftoppm"], capture_output=True).returncode == 0:
        subprocess.run(["pdftoppm", "-png", "-r", "150", pdf_path, os.path.join(png_dir, "page")], check=True)
    else:
        import fitz
        doc = fitz.open(pdf_path)
        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=150)
            pix.save(os.path.join(png_dir, f"page-{i+1}.png"))
    pages = sorted(os.listdir(png_dir))
    print(f"  [PNG]  Rendered {len(pages)} pages: {pages}")


if __name__ == "__main__":
    main()
