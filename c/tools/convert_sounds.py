#!/usr/bin/env python3
"""Compile measured beeper notes and rests; synthesize host-only WAV previews."""

import argparse
import json
from pathlib import Path
import subprocess
import wave

import numpy as np

PORT = Path(__file__).resolve().parents[1]
SAMPLE_RATE = 48000


def write_wav(path, samples):
    with wave.open(str(path), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(SAMPLE_RATE)
        output.writeframes((np.clip(samples, -1, 1) * 10000).astype("<i2").tobytes())


def analyze_recording(path):
    # The piezo's strongest resonance is around 4096 Hz, even when the underlying
    # beep repeats at 1024/2048 Hz. Use that band for timing, not pitch selection.
    from scipy.signal import butter, hilbert, sosfiltfilt
    result = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1",
                             "-ar", "24000", "-f", "f32le", "-"], check=True, capture_output=True)
    samples = np.frombuffer(result.stdout, dtype="<f4")
    filtered = sosfiltfilt(butter(3, [3700, 4500], fs=24000, btype="bandpass", output="sos"), samples)
    envelope = np.convolve(abs(hilbert(filtered)), np.ones(96) / 96, mode="same")
    active = envelope > envelope.max() * .4
    edges = np.diff(np.r_[False, active, False].astype(int))
    starts, ends = np.where(edges == 1)[0], np.where(edges == -1)[0]
    pulses = [[round(float(start / 24000), 4), round(float(end / 24000), 4)]
              for start, end in zip(starts, ends) if end - start > 240]
    return {"recording_seconds": round(len(samples) / 24000, 4), "measured_pulses_seconds": pulses}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--build-dir", type=Path, default=PORT / "build")
    parser.add_argument("--analyze", action="store_true", help="Measure the original OGG recordings with ffmpeg/scipy")
    args = parser.parse_args()
    config = json.loads((PORT / "assets/source/beeper-patterns.json").read_text())
    args.build_dir.mkdir(parents=True, exist_ok=True)
    output_dir = PORT / "assets/audio"
    output_dir.mkdir(parents=True, exist_ok=True)
    header = ["#ifndef HP_BEEPER_PATTERNS_H", "#define HP_BEEPER_PATTERNS_H", '#include "sound.h"',
              "typedef struct { uint16_t period, count; uint8_t tone_ms; } BeeperStep;",
              "typedef struct { const BeeperStep *steps; uint8_t step_count, repeat_count; uint16_t repeat_gap; } BeeperPattern;",
              "extern const BeeperPattern beeper_patterns[SOUND_COUNT];", "#endif\n"]
    arrays, patterns, reports, demo = [], ["    { 0, 0, 0, 0 }"], [], []
    data_bytes = 5 * 6  # Five native descriptors, including SOUND_NONE.
    for sound in config["sounds"]:
        rows, wave_steps, durations = [], [], []
        tone_count = 0
        for hz, qms in sound["steps"]:
            assert qms > 0 and 0 <= hz <= 10000
            if hz:
                period = round((config["clock_hz"] / hz - 236) / 8)
                count = round(hz * qms / 4000)
                assert 0 < period <= 65535 and 0 < count <= 65535
                actual_hz = config["clock_hz"] / (236 + 8 * period)
                seconds = count / actual_hz
                time = np.arange(round(seconds * SAMPLE_RATE)) / SAMPLE_RATE
                # A square-wave audition, not a recording copied into the game.
                samples = np.where((time * actual_hz) % 1 < .5, 1.0, -1.0)
                tone_count += 1
            else:
                period, count, seconds = 0, qms, qms / 4000
                samples = np.zeros(round(seconds * SAMPLE_RATE))
                actual_hz = 0
            rows.append(f"    {{ {period}, {count}, {round(seconds * 1000) if hz else 0} }}")
            wave_steps.append(samples)
            durations.append({"hz": hz, "actual_hz": round(actual_hz, 3), "qms": qms,
                              "period": period, "count": count, "actual_ms": round(seconds * 1000, 3)})
        arrays.append(f"static const BeeperStep {sound['name']}[] = {{\n" + ",\n".join(rows) + "\n};\n")
        gap = sound.get("repeat_gap_qms", 0)
        patterns.append(f"    {{ {sound['name']}, {len(rows)}, {sound['repeat']}, {gap} }}")
        data_bytes += len(rows) * 5
        waves = []
        for repeat in range(sound["repeat"]):
            waves.extend(wave_steps)
            if repeat + 1 < sound["repeat"]:
                waves.append(np.zeros(round(gap / 4000 * SAMPLE_RATE)))
        samples = np.concatenate(waves)
        write_wav(output_dir / f"{sound['name']}.wav", samples)
        demo.extend((samples, np.zeros(SAMPLE_RATE // 3)))
        report = {"name": sound["name"], "source": sound["source"], "repeat": sound["repeat"],
                  "repeat_gap_qms": gap, "pulses": tone_count * sound["repeat"],
                  "actual_seconds": round(len(samples) / SAMPLE_RATE, 5), "steps": durations}
        if args.analyze:
            analysis = analyze_recording(PORT.parent / "public/assets/sounds" / sound["source"])
            assert len(analysis["measured_pulses_seconds"]) == report["pulses"], sound["name"]
            report.update(analysis)
        reports.append(report)
    (args.build_dir / "beeper_patterns.h").write_text("\n".join(header))
    (args.build_dir / "beeper_patterns.c").write_text('#include "beeper_patterns.h"\n\n' + "\n".join(arrays) +
        "\nconst BeeperPattern beeper_patterns[SOUND_COUNT] = {\n" + ",\n".join(patterns) + "\n};\n")
    write_wav(output_dir / "beeper-demo.wav", np.concatenate(demo))
    (PORT / "assets/beeper-report.json").write_text(json.dumps({"pattern_bytes": data_bytes, "sounds": reports}, indent=2) + "\n")
    print(f"Compiled four beeper patterns in {data_bytes} bytes; WAV files are host-only previews")


if __name__ == "__main__":
    main()
