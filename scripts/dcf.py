#!/usr/bin/env python3
"""达摩达兰.skill 机械计算器：FCFF 两阶段 DCF、终值、每股价值、敏感性、隐含增速反推。

只算算术，不做假设。假设必须来自 SKILL.md 工作流的叙事与假设表。
用法示例：
  python3 dcf.py --revenue0 1000 --growth 0.20,0.18,0.15,0.12,0.10 \
      --ebit-margin 0.15,0.16,0.17,0.18,0.18 --tax 0.25 \
      --sales-to-capital 2.0 --wacc 0.09 --terminal-g 0.03 \
      --terminal-roic 0.12 --cash 200 --debt 300 --shares 100
收入与现金流单位任意但须一致；shares 与每股价值单位随之。
"""
import argparse
import json
import sys


def parse_list(s):
    return [float(x) for x in s.split(",") if x.strip() != ""]


def project_fcff(revenue0, growth, margins, tax, sales_to_capital):
    """逐年收入、NOPAT、再投资（增量收入/销售资本比）与 FCFF。"""
    if not (len(growth) == len(margins)):
        raise ValueError("growth 与 ebit-margin 年数必须一致")
    if sales_to_capital <= 0:
        raise ValueError("sales-to-capital 必须为正")
    rows, revenue = [], revenue0
    for g, m in zip(growth, margins):
        new_revenue = revenue * (1 + g)
        nopat = new_revenue * m * (1 - tax)
        reinvestment = (new_revenue - revenue) / sales_to_capital
        rows.append({
            "revenue": new_revenue,
            "ebit": new_revenue * m,
            "nopat": nopat,
            "reinvestment": reinvestment,
            "fcff": nopat - reinvestment,
        })
        revenue = new_revenue
    return rows


def dcf_value(rows, wacc, terminal_g, terminal_roic, terminal_margin, tax):
    if wacc <= terminal_g:
        raise ValueError("WACC 必须大于终值增长率 g")
    if terminal_roic <= 0:
        raise ValueError("terminal-roic 必须为正")
    pv_explicit = sum(r["fcff"] / (1 + wacc) ** (i + 1) for i, r in enumerate(rows))
    last_revenue = rows[-1]["revenue"]
    nopat_next = last_revenue * (1 + terminal_g) * terminal_margin * (1 - tax)
    # 稳定期自洽：再投资率 = g / ROIC
    fcff_next = nopat_next * (1 - terminal_g / terminal_roic)
    terminal_value = fcff_next / (wacc - terminal_g)
    pv_terminal = terminal_value / (1 + wacc) ** len(rows)
    return {
        "pv_explicit_fcff": pv_explicit,
        "terminal_value_at_horizon": terminal_value,
        "pv_terminal_value": pv_terminal,
        "enterprise_value": pv_explicit + pv_terminal,
        "terminal_share_of_ev": pv_terminal / (pv_explicit + pv_terminal)
        if (pv_explicit + pv_terminal) != 0 else None,
        "fcff_next_year": fcff_next,
    }


def value_per_share(ev, cash, debt, minority, shares):
    if shares <= 0:
        raise ValueError("shares 必须为正")
    equity = ev + cash - debt - minority
    return equity, equity / shares


def implied_terminal_g(rows, wacc, terminal_roic, terminal_margin, tax,
                       target_ev, lo=-0.05, hi=None):
    """二分法反推：给定目标企业价值，解隐含终值增长率 g。"""
    hi = wacc - 1e-6 if hi is None else hi

    def ev_at(g):
        return dcf_value(rows, wacc, g, terminal_roic, terminal_margin, tax)["enterprise_value"]

    if not (ev_at(lo) <= target_ev <= ev_at(hi)):
        return None
    for _ in range(100):
        mid = (lo + hi) / 2
        if ev_at(mid) < target_ev:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def main(argv=None):
    ap = argparse.ArgumentParser(description="FCFF DCF 机械计算器（达摩达兰.skill）")
    ap.add_argument("--revenue0", type=float, required=True, help="基期收入")
    ap.add_argument("--growth", required=True, help="显性期收入增速，逗号分隔，如 0.2,0.15,0.1")
    ap.add_argument("--ebit-margin", required=True, help="显性期 EBIT 利润率，逗号分隔")
    ap.add_argument("--tax", type=float, default=0.25)
    ap.add_argument("--sales-to-capital", type=float, required=True,
                    help="销售资本比：每单位增量收入需要的再投资 = 1/该值")
    ap.add_argument("--wacc", type=float, required=True)
    ap.add_argument("--terminal-g", type=float, required=True)
    ap.add_argument("--terminal-roic", type=float, required=True)
    ap.add_argument("--terminal-margin", type=float, default=None,
                    help="稳定期 EBIT 利润率，默认取显性期最后一年")
    ap.add_argument("--cash", type=float, default=0.0)
    ap.add_argument("--debt", type=float, default=0.0)
    ap.add_argument("--minority", type=float, default=0.0)
    ap.add_argument("--shares", type=float, default=1.0)
    ap.add_argument("--market-price", type=float, default=None,
                    help="给定市价时反推隐含终值增长率")
    args = ap.parse_args(argv)

    growth = parse_list(args.growth)
    margins = parse_list(args.ebit_margin)
    terminal_margin = args.terminal_margin if args.terminal_margin is not None else margins[-1]
    rows = project_fcff(args.revenue0, growth, margins, args.tax, args.sales_to_capital)
    result = dcf_value(rows, args.wacc, args.terminal_g, args.terminal_roic,
                       terminal_margin, args.tax)
    equity, per_share = value_per_share(result["enterprise_value"], args.cash,
                                        args.debt, args.minority, args.shares)
    out = {
        "projection": rows,
        **result,
        "equity_value": equity,
        "value_per_share": per_share,
        "sensitivity_wacc_x_terminal_g": {
            f"wacc{args.wacc + dw:+.3f}": {
                f"g{args.terminal_g + dg:+.3f}": value_per_share(
                    dcf_value(rows, args.wacc + dw, args.terminal_g + dg,
                              args.terminal_roic, terminal_margin, args.tax)["enterprise_value"],
                    args.cash, args.debt, args.minority, args.shares)[1]
                for dg in (-0.005, 0.0, 0.005)
                if args.wacc + dw > args.terminal_g + dg
            }
            for dw in (-0.01, 0.0, 0.01)
        },
    }
    if args.market_price is not None:
        target_ev = args.market_price * args.shares - args.cash + args.debt + args.minority
        out["implied_terminal_g_at_market_price"] = implied_terminal_g(
            rows, args.wacc, args.terminal_roic, terminal_margin, args.tax, target_ev)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
