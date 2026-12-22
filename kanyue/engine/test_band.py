"""Boundary check for the length clamp. No model, no network.

The fast path must return the text untouched inside the band, and must not attempt a
model call when the text is already in range. If this test hangs or throws a
connection error, enforce_band is calling the model when it should not.
"""
import sys

import story_engine as E

CH = {"id": "ch-000", "words_target": 1650}
DEAD = ("http://127.0.0.1:9", "no-such-model")   # a call here fails loudly


def words(n):
    return " ".join(["word"] * n)


def main():
    lo, hi = 1550, 1780
    for n, expect_call in ((1550, False), (1650, False), (1780, False)):
        out = E.enforce_band(DEAD[0], DEAD[1], CH, words(n), lo=lo, hi=hi)
        assert E.wc(out) == n, f"{n} words changed to {E.wc(out)} inside the band"
        print(f"  in-band {n:5d} -> untouched  (no model call, as required)")

    # below the floor: must try to repair, which means it must reach the network
    for n in (900, 1500):
        try:
            E.enforce_band(DEAD[0], DEAD[1], CH, words(n), lo=lo, hi=hi)
            raise AssertionError(f"{n} words returned without a repair attempt")
        except AssertionError:
            raise
        except Exception as e:
            print(f"  below  {n:5d} -> repair attempted ({type(e).__name__})  ok")

    for n in (1810, 2400):
        try:
            E.enforce_band(DEAD[0], DEAD[1], CH, words(n), lo=lo, hi=hi)
            raise AssertionError(f"{n} words returned without a trim attempt")
        except AssertionError:
            raise
        except Exception as e:
            print(f"  above  {n:5d} -> trim attempted   ({type(e).__name__})  ok")

    print("\nenforce_band: boundaries correct")


if __name__ == "__main__":
    sys.exit(main())
