from dataclasses import dataclass

BIN_CLEAR_POSE = "bin_clear"
BIN_DROP_POSE = "bin_drop"
RELEASE_S = 1.5


@dataclass(frozen=True)
class BinStage:
    name: str
    moves: tuple[tuple[str, tuple[float, ...]], ...]
    open_jaws: bool = False
    dwell_s: float = 0.0


def bin_routine(poses, bins):
    """Ordered actions. Outbound transport retains the grasp already commanded."""
    travel = tuple(poses["travel"])
    clear = tuple(bins[BIN_CLEAR_POSE])
    drop = tuple(bins[BIN_DROP_POSE])
    drive = tuple(poses["drive"])
    return (
        BinStage(
            "to_bin",
            (("ready_to_travel", travel), ("to_clear", clear), ("transfer", drop)),
        ),
        BinStage("release", (("release", drop),), open_jaws=True, dwell_s=RELEASE_S),
        BinStage(
            "back", (("back_to_clear", clear), ("to_drive", drive)), open_jaws=True
        ),
    )
