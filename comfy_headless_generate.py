import argparse
import json
import random
import shutil
import sys
from pathlib import Path


def parse_args():
    parser = argparse.ArgumentParser(
        description="Generate one image through ComfyUI internals without launching the web UI."
    )
    parser.add_argument(
        "--comfyui-path",
        default=r"E:\Brave Downloads\ComfyUI_windows_portable_nvidia",
        help="Path to the ComfyUI portable root.",
    )
    parser.add_argument(
        "--prompt",
        default=(
            "a sleek local AI workstation generating images without a visible UI, "
            "clean software engineering desk, glowing code screens, abstract neural "
            "network threads, premium futuristic digital art"
        ),
        help="Positive prompt to inject into the workflow.",
    )
    parser.add_argument(
        "--negative-prompt",
        default="",
        help="Optional negative prompt to inject when the workflow supports CLIP negative conditioning.",
    )
    parser.add_argument(
        "--output",
        default=str(Path("output") / "headless_comfyui_test.png"),
        help="Final image path to write.",
    )
    parser.add_argument("--seed", type=int, default=None, help="Optional fixed seed.")
    parser.add_argument("--width", type=int, default=1024, help="Latent/image width.")
    parser.add_argument("--height", type=int, default=1024, help="Latent/image height.")
    parser.add_argument("--steps", type=int, default=4, help="Sampler steps.")
    parser.add_argument("--cfg", type=float, default=1.0, help="Classifier-free guidance scale.")
    return parser.parse_args()


def resolve_comfy_paths(comfyui_path: str):
    root = Path(comfyui_path)
    candidates = [root / "ComfyUI_windows_portable", root]

    for portable_dir in candidates:
        python_exe = portable_dir / "python_embeded" / "python.exe"
        main_py = portable_dir / "ComfyUI" / "main.py"
        if python_exe.exists() and main_py.exists():
            return portable_dir, python_exe, main_py

    raise FileNotFoundError(f"Could not find ComfyUI portable structure under: {root}")


def inject_runtime_settings(
    workflow: dict,
    prompt: str,
    negative_prompt: str,
    seed: int,
    width: int,
    height: int,
    steps: int,
    cfg: float,
):
    prompt_updated = False
    if workflow.get("27", {}).get("class_type") == "CLIPTextEncode":
        workflow["27"]["inputs"]["text"] = prompt
        prompt_updated = True
    else:
        for node_id, node in workflow.items():
            if node.get("class_type") == "CLIPTextEncode" and node_id != "3":
                node["inputs"]["text"] = prompt
                prompt_updated = True
                break

    if not prompt_updated:
        raise RuntimeError("No positive CLIPTextEncode node found in workflow.")

    if negative_prompt.strip() and workflow.get("33", {}).get("class_type") == "ConditioningZeroOut":
        workflow["33"] = {
            "inputs": {
                "clip": ["30", 0],
                "text": negative_prompt.strip(),
            },
            "class_type": "CLIPTextEncode",
        }

    seed_updated = False
    if workflow.get("3", {}).get("class_type") == "KSampler":
        workflow["3"]["inputs"]["seed"] = seed
        seed_updated = True
    else:
        for node in workflow.values():
            if node.get("class_type") == "KSampler":
                node["inputs"]["seed"] = seed
                seed_updated = True
                break

    if not seed_updated:
        raise RuntimeError("No KSampler node found in workflow.")

    for node in workflow.values():
        if node.get("class_type") == "KSampler":
            node["inputs"]["steps"] = steps
            node["inputs"]["cfg"] = cfg
        elif node.get("class_type") == "EmptySD3LatentImage":
            node["inputs"]["width"] = width
            node["inputs"]["height"] = height


def main():
    args = parse_args()
    portable_dir, _, main_py = resolve_comfy_paths(args.comfyui_path)
    comfyui_dir = main_py.parent

    sys.path.insert(0, str(comfyui_dir))
    sys.argv = [str(main_py)]

    try:
        import torch

        if torch.cuda.is_available():
            vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
            print(f"[*] CUDA detected. Total VRAM: {vram_gb:.2f} GB")
            if vram_gb < 6.0:
                sys.argv.append("--lowvram")
            elif vram_gb < 10.0:
                sys.argv.append("--normalvram")
        else:
            print("[*] CUDA not detected. Forcing ComfyUI CPU mode.")
            sys.argv.append("--cpu")
    except Exception as exc:
        print(f"[*] VRAM detection skipped: {exc}")

    base_dir = Path(__file__).resolve().parent
    workflow_path = base_dir / "workflow_z_image_turbo.json"
    with open(workflow_path, "r", encoding="utf-8") as f:
        workflow = json.load(f)

    seed = args.seed if args.seed is not None else random.randint(1, 1125899906842624)
    inject_runtime_settings(
        workflow,
        args.prompt,
        args.negative_prompt,
        seed,
        args.width,
        args.height,
        args.steps,
        args.cfg,
    )

    output_path = Path(args.output)
    if not output_path.is_absolute():
        output_path = base_dir / output_path
    output_path.parent.mkdir(parents=True, exist_ok=True)

    print(f"[*] Loading ComfyUI from: {portable_dir}")
    print(f"[*] Seed: {seed}")
    print(f"[*] Size: {args.width}x{args.height}, steps: {args.steps}, cfg: {args.cfg}")
    print(f"[*] Prompt: {args.prompt}")
    if args.negative_prompt:
        print(f"[*] Negative prompt: {args.negative_prompt}")

    from main import start_comfyui
    import execution
    import comfy.model_management
    import folder_paths

    # Keep ComfyUI's temporary output inside this workspace, not inside the portable folder.
    workspace_comfy_output = base_dir / "output" / "_comfy_internal"
    workspace_comfy_output.mkdir(parents=True, exist_ok=True)
    if hasattr(folder_paths, "set_output_directory"):
        folder_paths.set_output_directory(str(workspace_comfy_output))

    _, prompt_server, _ = start_comfyui()
    cache_ram = min(32.0, max(4.0, comfy.model_management.total_ram * 0.25 / 1024.0))
    executor = execution.PromptExecutor(
        prompt_server,
        cache_type=execution.CacheType.CLASSIC,
        cache_args={"lru": 0, "ram": cache_ram},
    )

    prompt_id = f"codex_headless_{random.randint(1000, 9999)}"
    executor.execute(workflow, prompt_id, {}, ["18"])
    if not executor.success:
        raise RuntimeError("ComfyUI workflow execution failed.")

    outputs = executor.history_result.get("outputs", {})
    image_filename = None
    for node_output in outputs.values():
        images = node_output.get("images", [])
        if images:
            image_filename = images[0]["filename"]
            break

    if not image_filename:
        raise RuntimeError("Workflow completed but did not report an image filename.")

    generated_path = Path(folder_paths.get_output_directory()) / image_filename
    if not generated_path.exists():
        raise FileNotFoundError(f"Generated image was not found: {generated_path}")

    shutil.copy(generated_path, output_path)
    print(f"[+] Image generated: {output_path}")


if __name__ == "__main__":
    main()
