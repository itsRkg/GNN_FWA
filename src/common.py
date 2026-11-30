"""Shared helpers: project root, config loading, paths.

Kept tiny on purpose (bible rule 1). No Windows paths, no Streamlit (bible §4): this module must
import cleanly inside a Databricks notebook.
"""
import os
from pathlib import Path

import yaml


def project_root():
    """Project root = folder holding src/ and config/. Override with env var GNN_FWA_ROOT (Databricks)."""
    env = os.environ.get("GNN_FWA_ROOT")
    if env:
        return Path(env).resolve()
    return Path(__file__).resolve().parents[1]


def load_yaml(rel_path):
    with open(project_root() / rel_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def load_settings():
    return load_yaml("config/settings.yaml")


def load_synthetic_config():
    return load_yaml("config/synthetic.yaml")


def path_for(settings, path_key, file_key=None):
    """Absolute path for settings['paths'][path_key] (+ settings['files'][file_key]). Creates the folder."""
    folder = project_root() / settings["paths"][path_key]
    folder.mkdir(parents=True, exist_ok=True)
    if file_key is None:
        return folder
    return folder / settings["files"][file_key]
