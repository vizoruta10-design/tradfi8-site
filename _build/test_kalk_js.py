#!/usr/bin/env python3
"""Локальна звірка JS-формул калькуляторів (kalk_novi.K_MATH) з еталоном Python (kalk_formuly.py), TRADFI8-1032.

Потрібен рушій V8 для Python:  python3 -m pip install --target <тека> mini-racer
Запуск:  PYTHONPATH=<тека> python3 _build/test_kalk_js.py   (без рушія — пропуск із поясненням, код 0).
У CI не запускається (там немає рушія), тож CI перевіряє лише, що K_MATH вбудовано в сторінки (test_kalk.py).
"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kalk_formuly as K  # noqa: E402
import kalk_novi  # noqa: E402

try:
    from py_mini_racer import MiniRacer
except ImportError:
    print("Пропуск: немає py_mini_racer (див. докстрінг).")
    sys.exit(0)


def close(a, b, rel=1e-9):
    if a is None or b is None:
        return a is None and b is None
    return abs(a - b) <= rel * max(1.0, abs(a), abs(b))


def main():
    js = MiniRacer()
    js.eval(kalk_novi.K_MATH)
    rnd = random.Random(1032)
    bad, n = [], 0
    for _ in range(3000):
        args = (rnd.choice([1000, 100, 500]), rnd.randint(1, 50), round(rnd.uniform(700, 1150), 2),
                round(rnd.uniform(0, 25), 2), rnd.choice([0, 1, 2, 4, 12]), rnd.randint(1, 2200),
                round(rnd.uniform(0, 2), 2), rnd.choice([0, 0, 18, 23]))
        p = K.ovdp(*args)
        j = json.loads(js.eval(f"JSON.stringify(ovdpCalc({','.join(map(repr, args))}))"))
        n += 1
        for k in ("ytm", "paid", "received", "income", "dep_equiv"):
            if not close(p[k], j[k], 1e-7):
                bad.append(("ovdp", args, k, p[k], j[k]))
        if p["coupons"] != j["coupons"]:
            bad.append(("ovdp", args, "coupons", p["coupons"], j["coupons"]))
    for _ in range(1500):
        args = (rnd.randint(300, 10000) * 1000, rnd.randint(0, 80), round(rnd.uniform(0, 30), 1), rnd.randint(1, 30),
                rnd.choice(["ann", "cls"]))
        p = K.ipoteka(*args)
        j = json.loads(js.eval(f"(function(){{var r=ipotekaCalc({','.join(map(repr, args))});"
                               f"r.yearly=yearlyOf(r.rows);return JSON.stringify(r)}})()"))
        n += 1
        for k in ("loan", "first", "last", "total", "interest", "down"):
            if not close(p[k], j[k]):
                bad.append(("ipoteka", args, k, p[k], j[k]))
        if len(p["rows"]) != len(j["rows"]) or any(not close(a, b) for pr, jr in zip(p["rows"], j["rows"]) for a, b in zip(pr, jr)):
            bad.append(("ipoteka", args, "rows", len(p["rows"]), len(j["rows"])))
        if any(not close(a, b) for pr, jr in zip(K.yearly(p["rows"]), j["yearly"]) for a, b in zip(pr, jr)):
            bad.append(("ipoteka", args, "yearly", None, None))
    for b in bad[:20]:
        print("РОЗБІЖНІСТЬ", b)
    print(f"Звірка JS ↔ Python: випадків {n}, розбіжностей {len(bad)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
