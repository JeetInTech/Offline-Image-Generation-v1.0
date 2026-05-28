import os
import subprocess
import threading
from pathlib import Path
from typing import Callable

from local_ai_workstation.core.config import AppConfig


ProgressCallback = Callable[[float, str], None]


class ComfyUIProvider:
    """Runs ComfyUI as an isolated headless subprocess.

    Keeping inference outside the app server protects UI responsiveness and makes
    future provider swaps, low-VRAM modes, and cancellation easier.
    """

    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self._processes: dict[str, subprocess.Popen] = {}
        self._lock = threading.Lock()

    def generate(
        self,
        job_id: str,
        prompt: str,
        negative_prompt: str,
        output_path: Path,
        seed: int | None,
        on_progress: ProgressCallback,
        width: int = 1024,
        height: int = 1024,
        steps: int = 4,
        cfg: float = 1.0,
    ) -> Path:
        if not self.config.comfy_python.exists():
            raise FileNotFoundError(f"ComfyUI Python not found: {self.config.comfy_python}")
        if not self.config.headless_runner.exists():
            raise FileNotFoundError(f"Headless runner not found: {self.config.headless_runner}")

        cmd = [
            str(self.config.comfy_python),
            str(self.config.headless_runner),
            "--comfyui-path",
            str(self.config.comfyui_path),
            "--prompt",
            prompt,
            "--negative-prompt",
            negative_prompt,
            "--output",
            str(output_path),
            "--width",
            str(width),
            "--height",
            str(height),
            "--steps",
            str(steps),
            "--cfg",
            str(cfg),
        ]
        if seed is not None:
            cmd.extend(["--seed", str(seed)])

        env = os.environ.copy()
        env["PYTHONUTF8"] = "1"
        on_progress(0.05, "Launching ComfyUI worker")
        process = subprocess.Popen(
            cmd,
            cwd=str(self.config.root_dir),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=env,
        )
        with self._lock:
            self._processes[job_id] = process

        try:
            for raw_line in process.stdout or []:
                line = raw_line.strip()
                if not line:
                    continue
                progress = self._progress_from_line(line)
                on_progress(progress, line)
            return_code = process.wait()
        finally:
            with self._lock:
                self._processes.pop(job_id, None)

        if return_code != 0:
            raise RuntimeError(f"ComfyUI worker failed with exit code {return_code}")
        if not output_path.exists():
            raise FileNotFoundError(f"ComfyUI completed but output is missing: {output_path}")
        on_progress(1.0, "Image generated")
        return output_path

    def cancel(self, job_id: str) -> bool:
        with self._lock:
            process = self._processes.get(job_id)
        if not process or process.poll() is not None:
            return False
        process.terminate()
        return True

    @staticmethod
    def _progress_from_line(line: str) -> float:
        lower = line.lower()
        if "loading comfyui" in lower or "launching" in lower:
            return 0.08
        if "cuda" in lower or "device:" in lower:
            return 0.12
        if "requested to load" in lower or "prepared for dynamic vram" in lower:
            return 0.28
        if "model initialization complete" in lower:
            return 0.5
        if "100%|" in line:
            return 0.82
        if "image generated" in lower or "[+]" in line:
            return 1.0
        return 0.35
