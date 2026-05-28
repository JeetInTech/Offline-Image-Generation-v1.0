# Architecture Notes

## Runtime Principle

The application is now centered on a single native desktop UI: `desktop_workstation.py`. The desktop window owns the interactive workflow and launches provider-specific worker processes for inference, currently ComfyUI headless, so the UI remains responsive during long GPU jobs.

The previous browser/static UI has been removed to avoid maintaining two competing product surfaces.

## Why Process Isolation

ComfyUI and diffusion models allocate large GPU and CPU memory regions. Keeping inference in a subprocess gives the app clean cancellation, crash containment, future provider swaps, and more predictable VRAM cleanup after each job.

## Low VRAM Strategy

The default scheduler runs one generation at a time. This is intentional for 4 GB GPUs. The provider lets ComfyUI choose its own dynamic VRAM and low-VRAM paths. Higher concurrency should be enabled only after model residency, VRAM pressure, and queue priority policies are implemented.

## Expansion Points

- `providers/`: model execution backends.
- `plugins/`: plugin manifests and future Python/JS entry points.
- `workflows/`: reusable workflow definitions.
- `desktop_workstation.py`: official desktop UI and user workflow.
- `core/job_queue.py`: scheduling, prioritization, batching, cancellation.
- `core/storage.py`: projects, sessions, assets, metadata, reproducibility.

## Next Engineering Milestones

1. Move workflow dimensions and sampler settings from JSON into typed request parameters.
2. Add model registry and lazy warmup policy.
3. Add upload storage for reference images, masks, and source images.
4. Add editing providers for inpaint/outpaint/upscale/restoration.
5. Add per-job isolated ComfyUI database paths to avoid portable database lock warnings.
6. Add a node workflow schema that can compile to ComfyUI workflows.
