import queue
import threading
import uuid
from pathlib import Path

from local_ai_workstation.core.config import AppConfig
from local_ai_workstation.core.events import event_bus
from local_ai_workstation.core.storage import Storage
from local_ai_workstation.providers.comfyui import ComfyUIProvider


class JobQueue:
    def __init__(self, config: AppConfig, storage: Storage, provider: ComfyUIProvider) -> None:
        self.config = config
        self.storage = storage
        self.provider = provider
        self._queue: queue.Queue[str] = queue.Queue()
        self._stop = threading.Event()
        self._thread = threading.Thread(target=self._run, name="generation-worker", daemon=True)
        self._thread.start()

    def submit_generate(self, payload: dict) -> dict:
        prompt = str(payload.get("prompt", "")).strip()
        if not prompt:
            raise ValueError("Prompt is required.")
        negative_prompt = str(payload.get("negative_prompt", "")).strip()
        seed = payload.get("seed")
        seed = int(seed) if seed not in (None, "", "random") else None

        job_id = uuid.uuid4().hex
        output_path = self.config.output_dir / f"{job_id}.png"
        params = {
            "provider": "comfyui-headless",
            "mode": payload.get("mode", "text-to-image"),
            "aspect_ratio": payload.get("aspect_ratio", "1:1"),
            "resolution": payload.get("resolution", "512x512"),
            "advanced": payload.get("advanced", {}),
        }
        job = self.storage.create_job(
            job_id=job_id,
            kind="generate",
            prompt=prompt,
            negative_prompt=negative_prompt,
            params=params,
            output_path=str(output_path),
            seed=seed,
        )
        self._queue.put(job_id)
        event_bus.publish("job.created", job)
        return job

    def cancel(self, job_id: str) -> dict:
        cancelled_worker = self.provider.cancel(job_id)
        job = self.storage.update_job(
            job_id,
            status="cancelled",
            error="Cancelled by user",
            progress=0,
        )
        event_bus.publish("job.cancelled", job or {"id": job_id})
        return {"cancelled": bool(job), "worker_cancelled": cancelled_worker}

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                job_id = self._queue.get(timeout=0.25)
            except queue.Empty:
                continue
            try:
                self._run_job(job_id)
            finally:
                self._queue.task_done()

    def _run_job(self, job_id: str) -> None:
        job = self.storage.get_job(job_id)
        if not job or job["status"] == "cancelled":
            return

        self._publish_update(job_id, status="running", progress=0.02, message="Queued")
        output_path = Path(job["output_path"])

        def on_progress(progress: float, message: str) -> None:
            self._publish_update(job_id, progress=max(0.02, min(progress, 0.99)), message=message)

        try:
            result_path = self.provider.generate(
                job_id=job_id,
                prompt=job["prompt"],
                negative_prompt=job.get("negative_prompt") or "",
                output_path=output_path,
                seed=job["seed"],
                on_progress=on_progress,
            )
            final_job = self.storage.update_job(job_id, status="complete", progress=1.0, error=None)
            image = self.storage.add_image(
                image_id=uuid.uuid4().hex,
                job_id=job_id,
                path=str(result_path),
                prompt=job["prompt"],
                seed=job["seed"],
                metadata={"provider": "comfyui-headless", "params": job["params"]},
            )
            event_bus.publish("job.complete", final_job or {"id": job_id})
            event_bus.publish("image.created", image)
        except Exception as exc:
            failed = self.storage.update_job(
                job_id,
                status="failed",
                progress=0,
                error=str(exc),
            )
            event_bus.publish("job.failed", failed or {"id": job_id, "error": str(exc)})

    def _publish_update(self, job_id: str, **fields) -> None:
        message = fields.pop("message", None)
        job = self.storage.update_job(job_id, **fields)
        payload = job or {"id": job_id}
        if message:
            payload["message"] = message
        event_bus.publish("job.updated", payload)
