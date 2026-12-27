"""Encode race sprites with the engine's frame durations. Run from repo root."""
from pathlib import Path
import subprocess

if __name__ == "__main__":
    for gif in sorted(Path("assets/races").glob("?-?.gif")):
        delay = 120 if gif.stem in ("3-5","3-6") else 130
        subprocess.run(["ffmpeg","-loglevel","error","-y","-ignore_loop","1","-i",str(gif),
                        "-vf",f"setpts=N*{delay}/1000/TB,pad=ceil(iw/2)*2:ceil(ih/2)*2",
                        "-r",f"1000/{delay}","-c:v","libx264","-crf","27","-pix_fmt","yuv420p",
                        "-movflags","+faststart","-an",str(gif.with_suffix(".mp4"))],check=True)
