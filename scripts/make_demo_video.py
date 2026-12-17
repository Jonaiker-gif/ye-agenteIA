"""Encode actual browser screenshots captured through CUA into a subtitled MP4."""
import json
import shutil
import subprocess
from pathlib import Path

import imageio_ffmpeg


def main():
    root = Path(__file__).resolve().parents[1]
    out = root / "output/video"
    timeline = json.loads((out / "timeline.json").read_text(encoding="utf-8"))
    assert timeline["errors"] == 0 and len(timeline["frames"]) > 20
    frames = timeline["frames"]
    directory = timeline["framesDirectory"]
    speed = 2.0  # Slow the real capture for readable captions; no UI is fabricated.
    duration = timeline["duration"] * speed
    assert duration < 180
    concat = []
    for i, frame in enumerate(frames):
        next_time = frames[i+1]["time"] if i+1 < len(frames) else timeline["duration"]
        delta = max(0.04, next_time - frame["time"]) * speed
        concat.extend([f"file '{directory}/{frame['file']}'", f"duration {delta:.6f}"])
    concat.append(f"file '{directory}/{frames[-1]['file']}'")
    (out / "frames.txt").write_text("\n".join(concat), encoding="utf-8")
    shutil.copyfile("C:/Windows/Fonts/arial.ttf", out / "font.ttf")
    (out / "title.txt").write_text("YE | Agente musical en producción", encoding="utf-8")
    (out / "account-label.txt").write_text("Cuenta de prueba", encoding="utf-8")
    (out / "url.txt").write_text("https://ye-agenteia.onrender.com", encoding="utf-8")
    filters = [
        "scale=1280:600:force_original_aspect_ratio=decrease",
        "pad=1280:720:(ow-iw)/2:64+(600-ih)/2:color=0x0b0c0e",
        "drawtext=fontfile=font.ttf:textfile=title.txt:fontcolor=0xc8f36b:fontsize=25:x=24:y=14",
        "drawtext=fontfile=font.ttf:textfile=url.txt:fontcolor=0xb5bec8:fontsize=16:x=w-text_w-24:y=21",
        # Hide the personal email in the published demo. This overlay does not
        # change messages, sources, tool output, or test results.
        "drawbox=x=0:y=580:w=267:h=80:color=0x121417:t=fill",
        "drawtext=fontfile=font.ttf:textfile=account-label.txt:fontcolor=white:fontsize=17:x=25:y=606",
    ]
    markers = timeline["markers"]
    for i, marker in enumerate(markers):
        start = marker["time"] * speed
        end = markers[i+1]["time"] * speed if i+1 < len(markers) else duration
        name = f"caption-{i}.txt"
        (out / name).write_text(marker["label"], encoding="utf-8")
        filters.append(f"drawtext=fontfile=font.ttf:textfile={name}:fontcolor=white:fontsize=20:x=24:y=680:enable='between(t,{start:.3f},{end:.3f})'")
    filters.append("fps=12")
    command = [imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y",
        "-f", "concat", "-safe", "0", "-i", "frames.txt", "-vf", ",".join(filters),
        "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", "-t", f"{duration:.3f}", "ye-demostracion-produccion.mp4"]
    subprocess.run(command, cwd=out, check=True)
    info = {"duration_seconds": round(duration, 2), "source_frames": len(frames),
        "capture_errors": 0, "subtitled": True, "audio": False,
        "note": "Captura real de producción, reproducida más despacio para lectura. Correo personal oculto."}
    (out / "video-info.json").write_text(json.dumps(info, indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
