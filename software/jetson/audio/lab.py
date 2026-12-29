#!/usr/bin/python3 -I
"""Independent SILEX bench. Default is inspection only. No service or persistent audio changes."""

from pathlib import Path
import sys, os, contextlib, fcntl, re, subprocess as sp, signal, time, wave, tempfile, json, hashlib
import numpy as np

root = Path(__file__).resolve().parent
p = Path("/proc/asound/APE")


def run(*a, **kw):
    return sp.check_output(a, timeout=6, **kw).decode().strip()


def readctl(k, value=None):
    cmd = [
        "/usr/bin/amixer",
        "-c",
        "APE",
        "cget" if value is None else "cset",
        "name=" + k,
    ]
    if value is not None:
        cmd.append(str(value))
    return re.search("^  : values=(.*)$", run(*cmd), re.M).group(1)


def setctl(k, v):
    if readctl(k) != str(v) and readctl(k, v) != str(v):
        raise RuntimeError("Mixer verification failed: " + k)


def die(*_):
    raise InterruptedError("interrupted")


def occupied():
    return [
        str(q.relative_to(p))
        for q in p.glob("pcm*/sub*/status")
        if q.read_text().strip() != "closed"
    ]


def status():
    print(
        json.dumps(
            {
                "active_pcm": occupied(),
                "speaker_mux": readctl("I2S2 Mux"),
                "private_output": readctl("I2S3 Mux"),
                "private_input": readctl("ADMAIF14 Mux"),
                "default_sink": run("pactl", "get-default-sink"),
            },
            sort_keys=True,
        )
    )


def ensure(cond, msg):
    if not cond:
        raise RuntimeError(msg)


def debug(k):
    return run("/usr/bin/sudo", "-n", "/bin/cat", "/sys/kernel/debug/" + k)


def idle():
    ensure(
        (p / "id").read_text().strip() == "APE"
        and "ADMAIF13" in (p / "pcm12p/info").read_text(),
        "Unexpected card",
    )
    ensure(not occupied(), "APE already active")
    ensure(
        all(readctl(k + " Mux") == "0" for k in ("I2S2", "I2S3", "ADMAIF14")),
        "route occupied",
    )
    ensure(
        "Item0: 'ADMAIF13'" not in run("amixer", "-c", "APE", "scontents"),
        "Other route uses ADMAIF13",
    )
    ensure(debug("clk/i2s2/clk_enable_count") == "0", "External route already active")
    for grp in ["2430000", "c300000"]:
        ensure(
            "function=i2s3" not in debug("pinctrl/" + grp + ".pinmux/pinconf-groups"),
            "Spare interface mapped to pins",
        )
