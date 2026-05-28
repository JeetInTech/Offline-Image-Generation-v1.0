import os
from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class AppConfig:
    app_name: str = "Local AI Workstation"
    host: str = os.getenv("LAIW_HOST", "127.0.0.1")
    port: int = int(os.getenv("LAIW_PORT", "7861"))
    root_dir: Path = ROOT_DIR
    data_dir: Path = ROOT_DIR / "output" / "runtime"
    static_dir: Path = ROOT_DIR / "local_ai_workstation" / "static"
    output_dir: Path = ROOT_DIR / "output" / "library"
    workflow_path: Path = ROOT_DIR / "workflow_z_image_turbo.json"
    headless_runner: Path = ROOT_DIR / "comfy_headless_generate.py"
    comfyui_path: Path = Path(
        os.getenv("COMFYUI_PATH", r"E:\Brave Downloads\ComfyUI_windows_portable_nvidia")
    )
    max_parallel_jobs: int = int(os.getenv("LAIW_MAX_PARALLEL_JOBS", "1"))

    @property
    def database_path(self) -> Path:
        return self.data_dir / "workstation.sqlite3"

    @property
    def comfy_python(self) -> Path:
        portable = self.comfyui_path / "ComfyUI_windows_portable"
        preferred = portable / "python_embeded" / "python.exe"
        fallback = self.comfyui_path / "python_embeded" / "python.exe"
        return preferred if preferred.exists() else fallback


config = AppConfig()


def ensure_directories() -> None:
    config.data_dir.mkdir(parents=True, exist_ok=True)
    config.output_dir.mkdir(parents=True, exist_ok=True)
