import json
import subprocess
from pathlib import Path


def get_gpu_status(comfy_python: Path) -> dict:
    status = {
        "cuda_available": False,
        "device": "Unknown",
        "torch": None,
        "vram_total_mb": None,
        "vram_used_mb": None,
    }

    if comfy_python.exists():
        code = (
            "import json, torch; "
            "print(json.dumps({"
            "'torch': torch.__version__, "
            "'cuda_available': torch.cuda.is_available(), "
            "'device': torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'none'"
            "}))"
        )
        try:
            result = subprocess.run(
                [str(comfy_python), "-c", code],
                capture_output=True,
                text=True,
                timeout=20,
            )
            if result.returncode == 0:
                status.update(json.loads(result.stdout.strip().splitlines()[-1]))
        except Exception as exc:
            status["error"] = str(exc)

    try:
        smi = subprocess.run(
            [
                "nvidia-smi",
                "--query-gpu=memory.total,memory.used,utilization.gpu,temperature.gpu",
                "--format=csv,noheader,nounits",
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if smi.returncode == 0 and smi.stdout.strip():
            total, used, util, temp = [part.strip() for part in smi.stdout.splitlines()[0].split(",")]
            status.update(
                {
                    "vram_total_mb": int(total),
                    "vram_used_mb": int(used),
                    "utilization_percent": int(util),
                    "temperature_c": int(temp),
                }
            )
    except Exception:
        pass

    return status
