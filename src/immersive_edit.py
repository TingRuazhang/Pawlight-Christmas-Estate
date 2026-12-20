"""Make the music-led versions of the winter films.

The original edit was paced for a music-only screening.  This pass gives the
five gifts, eight album photos, and the final letter enough screen time while
keeping the original rendered frames.  The final mix intentionally contains
only the supplied score.  No narration or added sound effects are mixed into
the release videos.
"""
from __future__ import annotations

import json
import math
import subprocess as sp
from pathlib import Path

import numpy as np
import soundfile as sf

from winter_score import P, D, FPS, full, short, TITLES

VOICE_DIR = P / "audio" / "voiceover_segments"
SR = 44_100
INCLUDE_NARRATION = False


def segments(which: str):
    film = full() if which == "full" else short()
    result = []
    cursor = 0
    for cut in film:
        start = cursor / FPS
        end = (cursor + cut.n) / FPS
        # Keep the original camera motion and add a still hold after the
        # action. This preserves the score's beat relationship.
        if cut.name == "album" and which == "full":
            page_frames = [0, 273, 546, 819, cut.n]
            for a, b in zip(page_frames, page_frames[1:]):
                result.append({"name": cut.name, "source_start": start + a / FPS,
                               "source_end": start + b / FPS,
                               "factor": 1.0, "hold": 2.5})
        else:
            hold = 0.0
            if cut.name.startswith("gift"):
                hold = 2.0 if which == "full" else 2.25
            if which == "full" and cut.name == "signed":
                hold = 18.0
            result.append({"name": cut.name, "source_start": start,
                           "source_end": end, "factor": 1.0, "hold": hold})
        cursor += cut.n
    out = 0.0
    for row in result:
        row["output_start"] = out
        out += (row["source_end"] - row["source_start"]) * row["factor"] + row.get("hold", 0.0)
        row["output_end"] = out
    return result, out


def map_time(rows, source_seconds: float) -> float:
    for row in rows:
        if row["source_start"] <= source_seconds <= row["source_end"]:
            return row["output_start"] + (source_seconds - row["source_start"]) * row["factor"]
    return rows[-1]["output_end"]


def run_video(which: str, rows, work: Path):
    source = D / f"{TITLES[which]}.mp4"
    filters = []
    labels = []
    for i, row in enumerate(rows):
        label = f"v{i}"
        chain = (f"[0:v]trim=start={row['source_start']:.6f}:end={row['source_end']:.6f},"
                 f"setpts=(PTS-STARTPTS)*{row['factor']:.8f}")
        if row.get("hold", 0):
            # A literal cloned frame reads as a playback freeze.  Keep the
            # requested hold time for gifts, album pages, and the letter, but
            # add a very slow, shallow camera drift so every hold remains
            # visibly alive.  The 2% overscan keeps the crop edge-free.
            chain += (
                f",tpad=stop_mode=clone:stop_duration={row['hold']:.3f}"
                ",scale=2048:1152:flags=lanczos"
                ",crop=1920:1080:"
                "x='(in_w-out_w)/2+(in_w-out_w)*0.28*sin(n/150)':"
                "y='(in_h-out_h)/2+(in_h-out_h)*0.20*cos(n/180)',setsar=1"
            )
        filters.append(chain + f"[{label}]")
        labels.append(f"[{label}]")
    filters.append("".join(labels) + f"concat=n={len(labels)}:v=1:a=0[vout]")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(source),
           "-filter_complex", ";".join(filters), "-map", "[vout]",
           "-an", "-c:v", "libx264", "-preset", "fast", "-crf", "15.7",
           "-pix_fmt", "yuv420p", "-r", "60", "-movflags", "+faststart", str(work)]
    sp.run(cmd, check=True)


def add_tone(dst, start, duration, freqs, gain, decay=4.0):
    a = np.arange(max(1, int(duration * SR)), dtype=np.float32) / SR
    env = np.exp(-decay * a / max(duration, .01))
    wave = sum(np.sin(2 * np.pi * f * a) for f in freqs) / len(freqs)
    first = max(0, int(start * SR))
    last = min(len(dst), first + len(a))
    if last <= first:
        return
    count = last - first
    dst[first:last] += gain * wave[:count] * env[:count]


def mix_audio(duration: float, out: Path):
    # Keep the supplied BGM at its original tempo.  If the picture is longer
    # than the score, loop the score at a clean file boundary and trim it to
    # the exact final picture duration.  The release mix has no narration and
    # no added sound effects.
    filters = [
        f"[0:a]atrim=duration={duration:.3f},asetpts=PTS-STARTPTS,"
        "volume=0.34,alimiter=limit=0.96[aout]"
    ]
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-stream_loop", "-1",
           "-i", str(P / "audio" / "star.m4a"), "-filter_complex", ";".join(filters),
           "-map", "[aout]", "-t", f"{duration:.3f}", "-c:a", "aac",
           "-b:a", "192k", "-ar", str(SR), str(out)]
    sp.run(cmd, check=True)


def main():
    for which in ("full", "short"):
        rows, duration = segments(which)
        work = D / f"{TITLES[which]}_immersive_video.mp4"
        audio = D / f"{TITLES[which]}_immersive_audio.m4a"
        out = D / f"{TITLES[which]}.mp4"
        run_video(which, rows, work)
        mix_audio(duration, audio)
        cmd = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-i", str(work), "-i", str(audio),
               "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "copy",
               "-movflags", "+faststart", str(out)]
        sp.run(cmd, check=True)
        print(which, round(duration, 2), out, flush=True)


if __name__ == "__main__":
    main()
