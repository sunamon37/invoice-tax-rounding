#!/usr/bin/env python3
"""適格請求書（インボイス）の消費税額等を、税率ごとに合計してから
1回だけ端数処理して計算するCLI。

国税庁の案内では、消費税額等に1円未満の端数が生じる場合は
一の適格請求書につき税率ごとに1回の端数処理を行い、個々の商品ごとに
計算して合計することは認められません。端数処理の方法
（切捨て・切上げ・四捨五入）は任意です。

使い方:
  # 税抜明細（税率:金額 を並べる）
  python3 invoice_tax_rounding.py --exclusive 10:333 10:333 10:334 8:1000
  # 税込明細
  python3 invoice_tax_rounding.py --inclusive --rounding floor 10:60000 8:40000
"""
import argparse
import math
import sys
from collections import defaultdict
from fractions import Fraction

RATES = (10, 8)


def round_fraction(value: Fraction, mode: str) -> int:
    if mode == "floor":
        return math.floor(value)
    if mode == "ceil":
        return math.ceil(value)
    if mode == "half_up":
        return math.floor(value + Fraction(1, 2))
    raise ValueError(f"unknown rounding: {mode}")


def compute(items, inclusive: bool, rounding: str):
    """items: [(rate, amount_yen), ...] -> 税率ごとの結果リスト。

    明細ごとには丸めず、税率ごとに合計してから1回だけ端数処理する。
    """
    totals = defaultdict(int)
    for rate, amount in items:
        if rate not in RATES:
            raise ValueError(f"税率は10または8です: {rate}")
        if amount < 0:
            raise ValueError(f"金額は0以上です: {amount}")
        totals[rate] += amount
    results = []
    for rate in sorted(totals, reverse=True):
        total = totals[rate]
        if inclusive:
            exact = Fraction(total * rate, 100 + rate)
        else:
            exact = Fraction(total * rate, 100)
        tax = round_fraction(exact, rounding)
        results.append({
            "rate": rate,
            "base_total": total,
            "exact_tax": exact,
            "tax": tax,
        })
    return results


def parse_item(text: str):
    rate_s, sep, amount_s = text.partition(":")
    if not sep:
        raise argparse.ArgumentTypeError(
            f"税率:金額 の形で指定してください: {text}")
    try:
        return int(rate_s), int(amount_s)
    except ValueError:
        raise argparse.ArgumentTypeError(
            f"税率と金額は整数です: {text}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="インボイスの消費税額等を税率ごとに1回だけ端数処理して計算")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--exclusive", action="store_true",
                       help="明細金額は税抜")
    group.add_argument("--inclusive", action="store_true",
                       help="明細金額は税込")
    parser.add_argument("--rounding", choices=("floor", "ceil", "half_up"),
                        default="floor",
                        help="端数処理の方法（既定: floor=切捨て）")
    parser.add_argument("items", nargs="+", type=parse_item,
                        metavar="税率:金額",
                        help="例: 10:333 10:334 8:1000")
    args = parser.parse_args(argv)
    try:
        results = compute(args.items, inclusive=args.inclusive,
                          rounding=args.rounding)
    except ValueError as exc:
        print(f"エラー: {exc}", file=sys.stderr)
        return 2
    kind = "税込" if args.inclusive else "税抜"
    for r in results:
        print(f"{r['rate']}%対象 {kind}合計 {r['base_total']:,}円 "
              f"消費税額等 {r['tax']:,}円"
              f"（端数処理前 {float(r['exact_tax']):.4f}円、"
              f"{args.rounding}で1回）")
    print(f"消費税額等 合計 {sum(r['tax'] for r in results):,}円")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
