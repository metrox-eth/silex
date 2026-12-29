"""Pick a checked dimOS approach. No I/O, motor writes or firmware settings."""


def verified_approach(plan, comparison):
    knots = [tuple(a) for a in plan["knots"]]
    if plan["source"] != comparison["scene"] or not comparison["simulation_only"]:
        raise ValueError("Approach belongs to another scene")
    if list(map(tuple, comparison["original"]["waypoints"])) != knots[1:5]:
        raise ValueError("Recompute approach for these poses")
    # The approved interpolation is between the exact observation and hover targets.
    selected = comparison["direct"]
    route = list(map(tuple, selected["waypoints"]))
    if route != [knots[1], knots[3], knots[4]] or len(selected["analysis"]) != 2:
        raise ValueError("Recheck direct approach")
    for leg, (a, b) in zip(selected["analysis"], zip(route, route[1:])):
        if (
            leg["self_or_base"]
            or min(leg["arm_rim_mm"], leg["camera_rim_mm"], leg["jaw_floor_mm"]) <= 0
            or leg["J2_delta"] != b[1] - a[1]
            or b[1] < a[1]
        ):
            raise ValueError("Approach incompatible with monotone shoulder descent")
    return route[:2]
