#!/usr/bin/env python3
"""Check that expected sound clips really play in a recorded game-audio WAV.

For each (start_seconds, clip) pair, cut a window of the recording around
start_seconds, resample both to mono 16 kHz with ffmpeg, and find the best
normalized cross-correlation of the clip inside the window. The same window is
also correlated against control clips (the other clips in the list, any
--control files, or the time-reversed clip when there is nothing else), so a
match only counts when it clearly beats the controls.

Usage:
  python3 -I verify_audio.py game_audio.wav 14.0:flint_and_steel_1.ogg \
      18.9:diamond_sword_1.ogg 28.9:iron_sword_1.ogg --control crafting_table_1.ogg
  python3 -I verify_audio.py game_audio.wav --regions     # list non-silent stretches

start_seconds is measured from the start of the WAV (OpenAL's wave writer
starts the file when the sound engine starts). Use --regions to find them.
Needs ffmpeg on PATH and numpy (--install-numpy installs it with pip).
Exit code: 0 all pairs pass, 1 some pair fails, 2 usage/setup error.
"""
import argparse
import re
import subprocess
import sys

SR = 16000


def need_numpy(install):
    try:
        import numpy  # noqa: F401
    except ImportError:
        if not install:
            sys.exit("numpy is missing: rerun with --install-numpy, or: python3 -m pip install numpy")
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "numpy"], check=True)
    import numpy
    return numpy


def decode(path, start=None, dur=None):
    cmd = ["ffmpeg", "-v", "error", "-nostdin"]
    if start is not None:
        cmd += ["-ss", f"{max(0.0, start):.3f}"]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    res = subprocess.run(cmd, capture_output=True)
    if res.returncode != 0:
        sys.exit(f"ffmpeg failed on {path}: {res.stderr.decode(errors='replace').strip()}")
    return np.frombuffer(res.stdout, dtype=np.float32).astype(np.float64)


def best_corr(rec, clip):
    """Max |normalized cross-correlation| of clip slid over rec, and its offset in seconds."""
    n = min(len(clip), len(rec))
    if n == 0:
        return 0.0, 0.0
    c = clip[:n]
    cnorm = np.linalg.norm(c)
    if cnorm == 0:
        return 0.0, 0.0
    size = 1 << int(np.ceil(np.log2(len(rec) + n)))
    dots = np.fft.irfft(np.fft.rfft(rec, size) * np.conj(np.fft.rfft(c, size)), size)[: len(rec) - n + 1]
    energy = np.concatenate(([0.0], np.cumsum(rec * rec)))
    seg_norm = np.sqrt(np.maximum(energy[n:] - energy[:-n], 0.0))[: len(dots)]
    with np.errstate(divide="ignore", invalid="ignore"):
        corr = np.where(seg_norm > 1e-9, np.abs(dots) / (seg_norm * cnorm), 0.0)
    k = int(np.argmax(corr))
    return float(corr[k]), k / SR


def regions(wav, noise_db, min_silence):
    res = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", wav, "-af",
                          f"silencedetect=noise={noise_db}dB:d={min_silence}", "-f", "null", "-"],
                         capture_output=True, text=True)
    marks = re.findall(r"silence_(start|end): ([0-9.]+)", res.stderr)
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav],
                         capture_output=True, text=True).stdout.strip()
    print(f"duration {dur}s; non-silent regions (seconds from WAV start):")
    t = 0.0
    for kind, val in marks:
        v = float(val)
        if kind == "start" and v > t:
            print(f"  {t:8.3f} - {v:8.3f}")
        if kind == "end":
            t = v
    if dur and float(dur) - t > min_silence / 2 and (not marks or marks[-1][0] == "end"):
        print(f"  {t:8.3f} - {float(dur):8.3f}")


def parse_pair(text):
    start, sep, clip = text.partition(":")
    try:
        return float(start), clip
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected START_SECONDS:CLIP, got {text!r}") from None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("wav")
    ap.add_argument("pairs", nargs="*", type=parse_pair, metavar="START:CLIP")
    ap.add_argument("--control", action="append", default=[], help="extra control clip (repeatable)")
    ap.add_argument("--pre", type=float, default=0.5, help="seconds of window before START (default 0.5)")
    ap.add_argument("--post", type=float, default=1.0, help="seconds of window after the clip ends (default 1.0)")
    ap.add_argument("--min-corr", type=float, default=0.6, help="own-clip correlation needed (default 0.6)")
    ap.add_argument("--min-margin", type=float, default=0.3, help="lead over best control needed (default 0.3)")
    ap.add_argument("--regions", action="store_true", help="print non-silent regions of the WAV and exit")
    ap.add_argument("--noise-db", type=float, default=-45, help="silence threshold for --regions (default -45)")
    ap.add_argument("--min-silence", type=float, default=0.4, help="min silence length for --regions (default 0.4)")
    ap.add_argument("--install-numpy", action="store_true")
    a = ap.parse_args()

    if a.regions:
        regions(a.wav, a.noise_db, a.min_silence)
        return 0
    if not a.pairs:
        ap.error("give at least one START:CLIP pair, or --regions")

    global np
    np = need_numpy(a.install_numpy)
    clips = {}
    for path in [c for _, c in a.pairs] + a.control:
        if path not in clips:
            clips[path] = decode(path)

    failed = 0
    for start, clip in a.pairs:
        own = clips[clip]
        win_start = max(0.0, start - a.pre)
        rec = decode(a.wav, win_start, (start - win_start) + len(own) / SR + a.post)
        if len(rec) == 0:
            print(f"{start:8.3f}s {clip}: window is past the end of the WAV")
            failed += 1
            continue
        corr, off = best_corr(rec, own)
        controls = [(p, clips[p]) for p in dict.fromkeys([c for _, c in a.pairs] + a.control) if p != clip]
        if not controls:
            controls = [("reversed " + clip, own[::-1].copy())]
        ctrl = [(best_corr(rec, data)[0], name) for name, data in controls]
        cbest, cname = max(ctrl)
        ok = corr >= a.min_corr and corr - cbest >= a.min_margin
        failed += not ok
        print(f"{start:8.3f}s {clip}: own {corr:.3f} at {win_start + off:.2f}s | best control {cbest:.3f} "
              f"({cname}) | margin {corr - cbest:+.3f} -> {'PASS' if ok else 'FAIL'}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
