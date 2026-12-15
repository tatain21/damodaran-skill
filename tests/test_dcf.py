import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))
from dcf import project_fcff, dcf_value, value_per_share, implied_terminal_g


def test_projection_and_value():
    rows = project_fcff(1000, [0.10, 0.10], [0.20, 0.20], 0.25, 2.0)
    assert abs(rows[0]["revenue"] - 1100) < 1e-9
    # NOPAT=1100*0.2*0.75=165, 再投资=100/2=50, FCFF=115
    assert abs(rows[0]["fcff"] - 115) < 1e-9
    r = dcf_value(rows, wacc=0.09, terminal_g=0.03, terminal_roic=0.12,
                  terminal_margin=0.20, tax=0.25)
    assert r["enterprise_value"] > r["pv_explicit_fcff"] > 0
    assert 0 < r["terminal_share_of_ev"] < 1
    equity, per_share = value_per_share(r["enterprise_value"], 200, 300, 0, 100)
    assert abs(equity - (r["enterprise_value"] - 100)) < 1e-9
    assert abs(per_share - equity / 100) < 1e-9


def test_implied_g_roundtrip():
    rows = project_fcff(1000, [0.10, 0.08], [0.20, 0.20], 0.25, 2.0)
    ev = dcf_value(rows, 0.09, 0.03, 0.12, 0.20, 0.25)["enterprise_value"]
    g = implied_terminal_g(rows, 0.09, 0.12, 0.20, 0.25, ev)
    assert g is not None and abs(g - 0.03) < 1e-6


def test_wacc_must_exceed_g():
    rows = project_fcff(1000, [0.10], [0.20], 0.25, 2.0)
    try:
        dcf_value(rows, 0.03, 0.03, 0.12, 0.20, 0.25)
    except ValueError:
        return
    raise AssertionError("WACC <= g 应报错")
