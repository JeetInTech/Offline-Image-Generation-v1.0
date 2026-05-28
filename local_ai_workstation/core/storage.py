import json
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any


class Storage:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path
        self.json_path = database_path.with_name("workstation_state.json")
        self._lock = threading.RLock()
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._sqlite_enabled = True
        self._state: dict[str, Any] = {"jobs": {}, "images": {}, "prompt_history": []}
        try:
            self._init_schema()
        except sqlite3.Error as exc:
            self._sqlite_enabled = False
            self._load_json_state()
            print(f"[storage] SQLite unavailable, using JSON state: {exc}")

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                create table if not exists jobs (
                    id text primary key,
                    kind text not null,
                    status text not null,
                    prompt text not null,
                    negative_prompt text default '',
                    params_json text not null,
                    output_path text,
                    seed integer,
                    progress real default 0,
                    error text,
                    created_at real not null,
                    updated_at real not null
                );

                create table if not exists images (
                    id text primary key,
                    job_id text,
                    path text not null,
                    prompt text not null,
                    seed integer,
                    metadata_json text not null,
                    created_at real not null
                );

                create table if not exists prompt_history (
                    id integer primary key autoincrement,
                    prompt text not null,
                    negative_prompt text default '',
                    params_json text not null,
                    created_at real not null
                );
                """
            )

    def create_job(
        self,
        job_id: str,
        kind: str,
        prompt: str,
        negative_prompt: str,
        params: dict[str, Any],
        output_path: str,
        seed: int | None,
    ) -> dict[str, Any]:
        now = time.time()
        if not self._sqlite_enabled:
            job = {
                "id": job_id,
                "kind": kind,
                "status": "queued",
                "prompt": prompt,
                "negative_prompt": negative_prompt,
                "params": params,
                "output_path": output_path,
                "seed": seed,
                "progress": 0,
                "error": None,
                "created_at": now,
                "updated_at": now,
            }
            with self._lock:
                self._state["jobs"][job_id] = job
                self._state["prompt_history"].append(
                    {
                        "prompt": prompt,
                        "negative_prompt": negative_prompt,
                        "params": params,
                        "created_at": now,
                    }
                )
                self._save_json_state()
            return dict(job)

        with self._lock, self._connect() as conn:
            conn.execute(
                """
                insert into jobs (
                    id, kind, status, prompt, negative_prompt, params_json,
                    output_path, seed, progress, created_at, updated_at
                ) values (?, ?, 'queued', ?, ?, ?, ?, ?, 0, ?, ?)
                """,
                (
                    job_id,
                    kind,
                    prompt,
                    negative_prompt,
                    json.dumps(params, ensure_ascii=True),
                    output_path,
                    seed,
                    now,
                    now,
                ),
            )
            conn.execute(
                """
                insert into prompt_history (prompt, negative_prompt, params_json, created_at)
                values (?, ?, ?, ?)
                """,
                (prompt, negative_prompt, json.dumps(params, ensure_ascii=True), now),
            )
        return self.get_job(job_id)

    def update_job(self, job_id: str, **fields: Any) -> dict[str, Any] | None:
        if not fields:
            return self.get_job(job_id)
        fields["updated_at"] = time.time()
        if not self._sqlite_enabled:
            with self._lock:
                job = self._state["jobs"].get(job_id)
                if not job:
                    return None
                job.update(fields)
                self._save_json_state()
                return dict(job)

        assignments = ", ".join(f"{name} = ?" for name in fields)
        values = list(fields.values()) + [job_id]
        with self._lock, self._connect() as conn:
            conn.execute(f"update jobs set {assignments} where id = ?", values)
        return self.get_job(job_id)

    def add_image(
        self,
        image_id: str,
        job_id: str,
        path: str,
        prompt: str,
        seed: int | None,
        metadata: dict[str, Any],
    ) -> dict[str, Any]:
        now = time.time()
        if not self._sqlite_enabled:
            image = {
                "id": image_id,
                "job_id": job_id,
                "path": path,
                "prompt": prompt,
                "seed": seed,
                "metadata": metadata,
                "created_at": now,
            }
            with self._lock:
                self._state["images"][image_id] = image
                self._save_json_state()
            return dict(image)

        with self._lock, self._connect() as conn:
            conn.execute(
                """
                insert into images (id, job_id, path, prompt, seed, metadata_json, created_at)
                values (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    image_id,
                    job_id,
                    path,
                    prompt,
                    seed,
                    json.dumps(metadata, ensure_ascii=True),
                    now,
                ),
            )
        return self.get_image(image_id)

    def get_job(self, job_id: str) -> dict[str, Any] | None:
        if not self._sqlite_enabled:
            with self._lock:
                job = self._state["jobs"].get(job_id)
                return dict(job) if job else None

        with self._lock, self._connect() as conn:
            row = conn.execute("select * from jobs where id = ?", (job_id,)).fetchone()
        return self._job_row(row) if row else None

    def list_jobs(self, limit: int = 100) -> list[dict[str, Any]]:
        if not self._sqlite_enabled:
            with self._lock:
                jobs = sorted(
                    self._state["jobs"].values(),
                    key=lambda item: item.get("created_at", 0),
                    reverse=True,
                )
                return [dict(job) for job in jobs[:limit]]

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "select * from jobs order by created_at desc limit ?", (limit,)
            ).fetchall()
        return [self._job_row(row) for row in rows]

    def get_image(self, image_id: str) -> dict[str, Any] | None:
        if not self._sqlite_enabled:
            with self._lock:
                image = self._state["images"].get(image_id)
                return dict(image) if image else None

        with self._lock, self._connect() as conn:
            row = conn.execute("select * from images where id = ?", (image_id,)).fetchone()
        return self._image_row(row) if row else None

    def list_images(self, limit: int = 100) -> list[dict[str, Any]]:
        if not self._sqlite_enabled:
            with self._lock:
                images = sorted(
                    self._state["images"].values(),
                    key=lambda item: item.get("created_at", 0),
                    reverse=True,
                )
                return [dict(image) for image in images[:limit]]

        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "select * from images order by created_at desc limit ?", (limit,)
            ).fetchall()
        return [self._image_row(row) for row in rows]

    @staticmethod
    def _job_row(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        item["params"] = json.loads(item.pop("params_json") or "{}")
        return item

    @staticmethod
    def _image_row(row: sqlite3.Row) -> dict[str, Any]:
        item = dict(row)
        item["metadata"] = json.loads(item.pop("metadata_json") or "{}")
        return item

    def _load_json_state(self) -> None:
        if not self.json_path.exists():
            return
        try:
            loaded = json.loads(self.json_path.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                self._state.update(
                    {
                        "jobs": loaded.get("jobs", {}),
                        "images": loaded.get("images", {}),
                        "prompt_history": loaded.get("prompt_history", []),
                    }
                )
        except Exception:
            self._state = {"jobs": {}, "images": {}, "prompt_history": []}

    def _save_json_state(self) -> None:
        self.json_path.write_text(
            json.dumps(self._state, indent=2, ensure_ascii=True),
            encoding="utf-8",
        )
