"""Configuration loader for ActivityPulse."""

import json
import os
from typing import Any, Dict

DEFAULT_CONFIG: Dict[str, Any] = {
    "sample_interval_seconds": 10,
    "idle_threshold_seconds": 120,
    "report_interval_minutes": 30,
    "db_path": "activity_pulse.db",
    "reports_dir": "reports",
    "default_category": "Other",
    "categories": {
        "Coding": ["code", "vscode", "pycharm", "terminal", "powershell", "cmd", "git", "sublime", "neovim", "vim"],
        "Browser": ["chrome", "firefox", "edge", "brave", "opera", "safari"],
        "Writing & Study": ["word", "obsidian", "notion", "pdf", "acrobat", "docs", "notepad"],
        "Design & Media": ["photoshop", "figma", "canva", "blender", "premiere", "davinci", "vlc", "spotify"],
        "Communication": ["slack", "discord", "teams", "zoom", "outlook", "whatsapp", "telegram"],
    },
}


def load_config(path: str = "config.json") -> Dict[str, Any]:
    """Load configuration from JSON file, falling back to defaults."""
    config = dict(DEFAULT_CONFIG)
    if path and os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            user_cfg = json.load(f)
        for key, value in user_cfg.items():
            config[key] = value
    return config
