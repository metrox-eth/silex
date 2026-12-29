from pathlib import Path
import sys, subprocess as sp, fcntl, tempfile, time
import numpy as np

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
from front import speaker
from lab import idle, ensure, status, debug

src = root / "SILEX-online.wav"


def main():
    raw = sp.check_output(
        [
            "sox",
            "-D",
            str(src),
            "-t",
            "raw",
            "-e",
            "signed-integer",
            "-b",
            "16",
            "-c",
            "1",
            "-r",
            "48000",
            "-",
            "highpass",
            "210",
            "lowpass",
            "6500",
        ],
        timeout=3,
    )
    a = np.frombuffer(raw, "<i2").astype(float)
    ensure(152000 < len(a) < 157000, "input size")
    amp = np.max(np.abs(a))
    ensure(amp > 50, "no voice")
    x = np.tanh(4.0 * a / amp)
    x -= np.mean(x)
    x[:1000] *= np.linspace(0, 1, 1000)
    x[-1000:] *= np.linspace(1, 0, 1000)
    # Emphasise quieter syllables without exceeding the previous sample peak.
    # Estimate intensity in 5 ms blocks, fade the boost between words.
    bs = 240
    x0 = x.copy()
    blocks = np.pad(x, (0, (-len(x)) % bs)).reshape(-1, bs)
    rms = np.sqrt(np.mean(blocks**2, axis=1))
    local = np.sqrt(np.convolve(rms * rms, np.hanning(9) / 4, mode="same"))
    w = np.clip((local - 0.013) / 0.059, 0, 1)
    want = np.clip((0.63 / (local + 1e-5)) ** 0.84, 1, 3.6)
    g = 1 + (want - 1) * w
    g = np.convolve(np.pad(g, (4, 4), mode="edge"), np.hanning(9) / 4, mode="valid")
    curve = np.interp(np.arange(len(x)), np.arange(len(g)) * bs + bs / 2, g)
    # Smooth knee with a linear lower section.
    y = x * curve
    v = np.abs(y)
    threshold = 0.645
    x = np.sign(y) * np.where(
        v < threshold,
        v,
        threshold + (1 - threshold) * np.tanh((v - threshold) / (1 - threshold)),
    )
    x -= np.mean(x)
    x[:720] *= np.linspace(0, 1, 720)
    x[-720:] *= np.linspace(1, 0, 720)
    for title, q in [("prior", x0), ("levelled", x)]:
        q = q / np.max(abs(q))
        r = np.sqrt(
            np.mean(np.pad(q, (0, (-len(q)) % bs)).reshape(-1, bs) ** 2, axis=1)
        )
        print(
            title,
            "relative RMS dB",
            round(float(10 * np.log10(np.mean(q**2))), 2),
            "95th percentile short RMS",
            round(float(20 * np.log10(np.percentile(r, 95))), 2),
        )

    x = (np.rint(6989 * x / np.abs(x).max()) * 4).astype("<i2")
    print(
        "voice peak and rms dBFS",
        np.round(
            20
            * np.log10(
                np.array([np.max(np.abs(x)), np.mean(x.astype(float) ** 2) ** 0.5])
                / 32768
            ),
            1,
        ),
        flush=True,
    )
    x = np.pad(x, (7680, 5760 + (256 - ((len(x) + 13440) % 256)) % 256))
    x = np.column_stack((x, x))
    ensure(
        len(x) <= 172800
        and np.max(np.abs(x.astype(int))) <= 27960
        and len(x) % 256 == 0,
        "clip guard",
    )
    print(
        "speech + 160ms lead / 120ms trail, length",
        round(len(x) / 48000, 3),
        flush=True,
    )
    if sys.argv[1:] == ["--render"]:
        import wave

        with wave.open("SILEX-preview.wav", "wb") as preview:
            preview.setparams((2, 2, 48000, 0, "NONE", "not compressed"))
            preview.writeframes(x.tobytes())
        return
    if sys.argv[1:] != ["--once"]:
        raise SystemExit(
            "Use --render to prepare a WAV or --once for the Jetson speaker."
        )
    with open(root / "audio.lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        idle()
        if sys.argv[1:] == ["--once"]:
            with tempfile.TemporaryDirectory() as tmp, speaker():
                print("START", time.strftime("%T"), flush=True)
                with sp.Popen(
                    [
                        "/usr/bin/timeout",
                        "-k",
                        ".04",
                        "3.85",
                        str(root / "level395"),
                        "--bounded-stdin",
                    ],
                    stdin=sp.PIPE,
                    env={"HOME": tmp, "LANG": "C", "PATH": "/usr/bin:/bin"},
                ) as player:
                    try:
                        player.stdin.write(x.tobytes())
                        player.stdin.close()
                        time.sleep(0.3)
                        print(
                            Path("/proc/asound/APE/pcm12p/sub0/hw_params")
                            .read_text()
                            .strip()
                            .replace("\n", " "),
                            debug("clk/i2s2/clk_rate"),
                            flush=True,
                        )
                        ensure(player.wait(timeout=4) == 0, "writer failed")
                        print("END", time.strftime("%T"), flush=True)
                    finally:
                        if player.poll() is None:
                            player.terminate()
                            player.wait(timeout=1)
        status()


if __name__ == "__main__":
    main()
