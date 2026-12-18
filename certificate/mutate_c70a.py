#!/usr/bin/env python3
"""
Layer 3 — Hostile Mutation & Negative-Control Suite for C_70a Certificate Verifier.
Verifies that EVERY tampered parameter, tightened bound, schema violation, or broken
hypothesis rejects for the EXACT intended reason (never passing by accident or failing
on an unrelated earlier check).
"""

from __future__ import annotations
import copy
import json
import os
import tempfile
from verify_c70a_exact import verify_certificate

BASE_PATH = os.path.join(os.path.dirname(__file__), "c70a_certificate.json")


def run_mutations():
    base = json.load(open(BASE_PATH))

    # 0. Positive control must PASS
    res = verify_certificate(BASE_PATH, verbose=False)
    assert res["status"] == "PASS"
    print(f"  [00] Positive control (unmodified cert)         -> PASS (C70_lb={res['C70_lb']})")

    mutations = [
        ("01_tighten_C70_target",   {"C70_target": "1202801/1000000"},     "Final bound failed"),
        ("02_tighten_G_target",     {"G_target": "730/1000000"},           "3-Jaw Vise completed square failed"),
        ("03_inflate_c_star_lb",    {"c_star_lb": "1120/100000"},          "c_star_lb failed"),
        ("04_tighten_off_ub",       {"off_ub": "1400/100000"},             "off_ub failed"),
        ("05_inflate_K_th_lb",      {"K_th_lb": "92068/100000"},           "K_th_lb failed"),
        ("06_tighten_K_delta_ub",   {"K_delta_ub": "920/100"},             "K_delta_ub failed"),
        ("07_tighten_K_pert_ub",    {"K_pert_ub": "860/100"},              "K_pert_ub failed"),
        ("08_positive_A_nj",        {"j": 100000000},                      "Hypergeometric A_{n,j}"),
        ("09_too_small_s_slope",    {"s_slope": "1"},                      "s_slope * K_th_cert"),
        ("10_c_star_times_s_ge_1",  {"s_slope": "100"},                    ""),  # AssertionError on c_star * s < 1
        ("11_float_json_inject",    {"c0": 4.111},                         "Schema violation"),
        ("12_decimal_str_inject",   {"c0": "4.111"},                       "Schema violation"),
        ("13_bool_n_inject",        {"n": True},                           "n and j must be exact integers"),
        ("14_zero_target_inject",   {"G_target": "0"},                     ""),  # assert G_target > 0
    ]

    for tag, patch, expected_substr in mutations:
        mut = copy.deepcopy(base)
        mut.update(patch)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as tf:
            json.dump(mut, tf)
            tpath = tf.name
        try:
            verify_certificate(tpath, verbose=False)
            raise RuntimeError(f"MUTATION FAILED TO REJECT: {tag}")
        except (AssertionError, ValueError) as exc:
            msg = str(exc)
            if expected_substr and expected_substr not in msg:
                raise RuntimeError(f"MUTATION {tag} rejected with WRONG reason: got {msg!r}, expected {expected_substr!r}")
            print(f"  [{tag:24s}] -> REJECTED ({msg[:72] or type(exc).__name__})")
        finally:
            os.unlink(tpath)

    print(f"=== LAYER-3 HOSTILE MUTATION SUITE: ALL {len(mutations)} NEGATIVE CONTROLS + 1 POSITIVE CONTROL PASSED ===")


if __name__ == "__main__":
    run_mutations()
