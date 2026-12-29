import contextlib, signal
from lab import idle, ensure, readctl, setctl, run, debug, die


@contextlib.contextmanager
def speaker():
    idle()
    keys = [
        "I2S2 " + k
        for k in (
            "Sample Rate",
            "Playback Audio Bit Format",
            "Client Bit Format",
            "Playback Audio Channels",
            "Client Channels",
            "BCLK Ratio",
            "codec frame mode",
            "codec master mode",
            "Loopback",
            "Mux",
        )
    ]
    before = run("amixer", "-c", "APE", "contents")
    saved = {k: readctl(k) for k in keys}
    ensure(
        list(saved.values())
        == ["44100", "1", "2", "2", "0", "0", "1", "2", "off", "0"],
        "prior mixer state changed",
    )
    pins = debug("pinctrl/2430000.pinmux/pinmux-pins")
    ensure(
        all(
            "function i2s2 group soc_gpio" + k in pins
            for k in ("41_ph7", "42_pi0", "44_pi2")
        ),
        "pin function changed",
    )
    sigs = (signal.SIGINT, signal.SIGTERM, signal.SIGHUP)
    prev = {s: signal.signal(s, die) for s in sigs}
    try:
        # Use negotiated rate, sample width and channel count from the direct PCM writer.
        for k, v in zip(keys, [0, 0, 0, 0, 0, 0, 1, 2, "off", 13]):
            setctl(k, v)
        ensure(
            readctl("I2S2 Mux") == "13" and readctl("I2S2 Loopback") == "off",
            "wrong route",
        )
        yield
    finally:
        for s in sigs:
            signal.signal(s, signal.SIG_IGN)
        bad = []
        for k, v in reversed(list(saved.items())):
            try:
                setctl(k, v)
            except Exception as e:
                bad.append(str(e))
        for s, old in prev.items():
            signal.signal(s, old)
        ensure(not bad, "Restore failed " + str(bad))
        idle()
        ensure(before == run("amixer", "-c", "APE", "contents"), "mixer diff")
        print("All controls restored and PCM closed", flush=True)
