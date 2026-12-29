"""One closing ramp with a shorter lookahead near the fold. No firmware writes."""

import time
from pick import G, JawMotion, require, set_jaw, grip as normal


def grip(b, stop, want):
    if want not in (1434, 1500):
        return normal(b, stop, want)
    jaw = JawMotion(G.gap_mm(want, "closing") / 1000, True)
    t = time.monotonic()
    last = b.sample()[7]["goal"]
    while True:
        stop()
        d = b.sample()[7]
        q = d["q"]
        require(1422 <= q <= 2998 and not d["state"] and d["goal"] == last, "Jaw state")
        elapsed = time.monotonic() - t
        m = jaw.update(elapsed, G.gap_mm(q, "closing") / 1000)
        require(elapsed < 3.8 and d["load"] < 230, "Jaw resistance")
        contact = d["load"] >= (120 if q < 1580 else 220)
        if contact or m == "resting" or (last == want and m == "reached"):
            break
        # Advance along measured travel. The last 16 mm use a shorter lookahead.
        nxt = max(want, q - (95 if q > 2100 else 47 if q > 1580 else 22))
        if nxt < last:
            set_jaw(b.bus, nxt)
            last = nxt
        time.sleep(0.014)
    print("Contact sample", m, q, last, d["load"], flush=True)
    # Hold the most recent bounded request if it settles without sustained effort.
    # Freeze slightly ahead of the readback if contact is already visible.
    if contact or m == "resting":
        last = max(want, q - 10)
        set_jaw(b.bus, last)
    group = []
    for i in range(22):
        stop()
        d = b.sample()[7]
        require(
            d["load"] < 230 and d["goal"] == last and not d["state"],
            "Jaw remains loaded",
        )
        group.append(d)
        if len(group) >= 3 and all(
            v["load"] < 175 and not v["moving"] and abs(v["q"] - v["goal"]) <= 34
            for v in group[-3:]
        ):
            print("Jaw hold", d["q"], last, d["load"], flush=True)
            return last
        time.sleep(0.018)
    raise RuntimeError("Check held gap")
