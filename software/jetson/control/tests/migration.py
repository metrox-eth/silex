"""NormaCore ST3215 operating profile for the SILEX ElRobot follower.

Use separate RAM transactions. Never span the torque switch or the target
registers. Only restore the known temporary trial settings, on explicit use.
"""

import time

SPEED = 600
ACC = 30
CAP = 500
OVERLOAD = 25
TRIP_TIME = 200
SETTLE = 0.4
NORMAL = (SPEED, ACC, CAP)


# The only old registers that can be migrated. Never used to drive the arm.
def legacy(j):
    return (35 if j in (2, 4, 8) else 175, 2, 500 if j == 8 else 190)


def values(d):
    return (d["speed"], d["acc"], d["cap"])


def check(ok, msg):
    if not ok:
        raise RuntimeError(msg)


def check_preset(link, j):
    data = link.read(j, 13, 24)
    check(
        data[0] == 70
        and data[3] + 256 * data[4] == CAP
        and data[5] == 12
        and (data[6] & 44) == 44
        and data[22] == TRIP_TIME
        and data[23] == OVERLOAD,
        f"J{j} check stored servo protection",
    )


def ram_only(link, j, address, new):
    check(
        j in range(1, 9) and (address, new) in ((41, ACC), (46, SPEED), (48, CAP)),
        "Profile write rejected",
    )
    size = 1 if address == 41 else 2
    send = link.sdk.write1ByteTxRx if size == 1 else link.sdk.write2ByteTxRx
    status, alarm = send(link.port, j, address, new)
    check(status == 0 and alarm == 0, f"J{j} profile reply {status}/{alarm}")
    check(
        int.from_bytes(bytes(link.read(j, address, size)), "little") == new,
        f"J{j} profile verification",
    )


def apply(link, j, d, guard):
    if values(d) == NORMAL:
        return
    check(values(d) == legacy(j), f"J{j} settings changed")
    check_preset(link, j)
    for key, reg, new in (("acc", 41, ACC), ("speed", 46, SPEED), ("cap", 48, CAP)):
        if d[key] == new:
            continue
        guard()
        ram_only(link, j, reg, new)
        r = link.sample()[j - 1]
        check(
            (d["on"], d["goal"]) == (r["on"], r["goal"])
            and not r["moving"]
            and abs(r["q"] - d["q"]) <= 4,
            f"J{j} changed during profile update",
        )


def stationary(link, expected):
    """Only apply to already holding axes at rest. Never start a passive joint."""
    a = link.sample()
    check(
        len(a) == 8 and all(d["goal"] == g for d, g in zip(a, expected)),
        "Targets changed",
    )
    for j, d in enumerate(a, 1):
        check_preset(link, j)
        check(values(d) in (legacy(j), NORMAL), f"J{j} unknown trial profile")
        check(
            not d["moving"]
            and d["on"] == int(j != 4)
            and d["load"] < 90
            and d["state"] == 0
            and (j == 4 or abs(d["q"] - d["goal"]) <= 5),
            f"J{j} not resting",
        )

    def unchanged():
        for j, (old, now) in enumerate(zip(a, link.sample()), 1):
            check(
                old["on"] == now["on"]
                and old["goal"] == now["goal"]
                and not now["moving"]
                and abs(old["q"] - now["q"]) <= 4
                and now["load"] < 90
                and not now["state"],
                f"J{j} unexpected movement",
            )

    time.sleep(0.15)
    unchanged()
    for j, d in enumerate(a, 1):
        if d["on"]:
            apply(link, j, d, unchanged)
    time.sleep(0.15)
    unchanged()
    return link.sample()
