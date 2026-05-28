import json
from dataclasses import dataclass
from pathlib import Path


@dataclass
class PluginManifest:
    id: str
    name: str
    version: str
    entry: str
    capabilities: list[str]


class PluginManager:
    """Small manifest loader for future provider, node, and tool plugins."""

    def __init__(self, plugin_dir: Path) -> None:
        self.plugin_dir = plugin_dir

    def discover(self) -> list[PluginManifest]:
        manifests: list[PluginManifest] = []
        if not self.plugin_dir.exists():
            return manifests
        for manifest_path in self.plugin_dir.glob("*/plugin.json"):
            try:
                data = json.loads(manifest_path.read_text(encoding="utf-8"))
                manifests.append(
                    PluginManifest(
                        id=data["id"],
                        name=data.get("name", data["id"]),
                        version=data.get("version", "0.0.0"),
                        entry=data.get("entry", ""),
                        capabilities=list(data.get("capabilities", [])),
                    )
                )
            except Exception:
                continue
        return manifests
