"""Onboard protection settings and observed register units. No profile writes."""

CAP = 500
OVERLOAD = 25
TRIP_TIME = 200
SETTLE = 0.4


def values(d):
    return (d["speed"], d["acc"], d["cap"])
