from pad import LAYOUT, Controls


def ready(id):
    p = Controls(id)
    for a in range(8):
        p.feed(0, 130, a, -32767 if a in p.triggers else 0)
    return p


for id in LAYOUT:
    for a, cmd, index, sign in [
        (0, "pose", 3, -1),
        (1, "pose", 2, 1),
        (2, "move", 2, -1),
        (3, "move", 1, -1),
    ]:
        p = ready(id)
        p.feed(0, 1, p.enable, 1)
        n = p.sticks[a]
        for x in [32767, 12800, -29700]:
            p.feed(1, 2, n, x)
            v = p.demand()
            assert v[0] == cmd and v[index] * sign * x > 0, (v, a, x)
        assert p.feed(1, 1, p.enable, 0) == "release" and p.demand()[0] == "idle"
        p.feed(2, 1, p.enable, 1)
        assert p.demand()[0] == "idle"
    p = ready(id)
    assert p.feed(0.1, 1, p.enable, 1) == "enable"
    for hat, cmd in [(-32767, "up"), (32767, "down")]:
        assert p.feed(0.12, 2, 7, hat) == cmd
        assert p.feed(0.13, 2, 7, hat) == None
        p.feed(0.15, 2, 7, 0)
        p.demand()
    p.feed(1, 2, 6, 32767)
    assert p.demand() == ("move", 0.0, -0.19, 0.0)
    p.feed(1.1, 2, 6, 0)
    assert p.demand()[0] == "idle"
    for i in p.triggers:
        p.feed(2, 2, i, 31000)
        assert p.demand()[0] == "pose"
        p.feed(2, 2, i, -32767)
        assert p.demand()[0] == "idle"
    p.feed(3, 2, p.sticks[3], -25000)
    p.feed(3, 2, p.sticks[0], 21000)
    v = p.demand()
    assert v[0] == "move" and v[1] > 0 and v[3] < 0
    assert p.feed(3.2, 1, p.stop, 1) == "B" and p.demand()[0] == "idle" and not p.quit
    p = ready(id)
    assert (
        p.feed(0.1, 1, p.start, 1) == "connect" and p.feed(0.11, 1, p.start, 1) is None
    )
    assert p.feed(0.12, 1, p.start, 0) is None and not p.quit
    assert p.feed(0.2, 1, p.select, 1) == "workshop" and p.quit
    assert {p.start, p.select}.isdisjoint(set(p.preview) | {p.stop, p.enable})
    p = ready(id)
    p.feed(0, 129, p.enable, 1)
    p.feed(0.2, 2, p.sticks[3], -32767)
    assert p.demand()[0] == "idle"
    print(
        id,
        "passed axes, combined turn, posture edges, triggers, R1 release, B, held at startup, Start and Select",
    )
