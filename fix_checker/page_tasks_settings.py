"""Regression Tasks and Settings pages."""
from __future__ import annotations

from tkinter import filedialog

import customtkinter as ctk

from .config import C, FONT
from .models import RegressionTask
from .widgets import card, entry, ghost_btn, label, primary_btn


class TasksSettingsMixin:
    """Saved regression flows and the app settings form."""

    # -- Regression Tasks --------------------------------------------------
    def _build_tasks(self, parent) -> None:
        head = card(parent)
        head.pack(fill="x", padx=22, pady=(16, 10))
        label(head, "Regression Tasks", size=16, bold=True).pack(
            anchor="w", padx=14, pady=(10, 2)
        )
        label(head, "Flows replayed after every commit.", size=12, color=C["muted"]).pack(
            anchor="w", padx=14, pady=(0, 8)
        )
        primary_btn(head, "+ Add regression task", self.add_task).pack(
            anchor="w", padx=14, pady=(0, 12)
        )

        self.tasks_list = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        self.tasks_list.pack(fill="both", expand=True, padx=22, pady=(0, 16))
        self.refresh_tasks()

    def refresh_tasks(self) -> None:
        if not hasattr(self, "tasks_list"):
            return
        for child in self.tasks_list.winfo_children():
            child.destroy()
        for task in self.tasks:
            row = card(self.tasks_list)
            row.pack(fill="x", pady=5)

            top = ctk.CTkFrame(row, fg_color="transparent")
            top.pack(fill="x", padx=14, pady=(10, 0))
            label(top, task.name or "untitled", size=14, bold=True).pack(side="left")
            ghost_btn(top, "Delete", lambda t=task: self.delete_task(t)).pack(side="right")

            label(row, f"path: {task.path}", size=11, color=C["muted"]).pack(
                anchor="w", padx=14
            )
            label(
                row,
                task.steps or "—",
                size=12,
                color=C["muted"],
                wraplength=900,
                justify="left",
            ).pack(anchor="w", padx=14, pady=(2, 10))

    def add_task(self) -> None:
        self.tasks.append(RegressionTask(name="New task", path="/", steps=""))
        self.save_state()
        self.refresh_tasks()

    def delete_task(self, task) -> None:
        self.tasks = [t for t in self.tasks if t.id != task.id]
        self.save_state()
        self.refresh_tasks()

    # -- Settings ----------------------------------------------------------
    def _build_settings(self, parent) -> None:
        body = card(parent)
        body.pack(fill="both", expand=True, padx=22, pady=16)
        label(body, "Settings", size=16, bold=True).pack(anchor="w", padx=14, pady=(12, 8))

        self.set_key = self._field(body, "OpenAI API key")
        self.set_model = self._field(body, "Model name")
        self.set_url = self._field(body, "Base site URL")
        self.set_repo = self._field(body, "Git repo path")

        self.set_auto = ctk.CTkSwitch(
            body,
            text="Auto-run after every commit",
            font=(FONT, 13),
            text_color=C["text"],
            progress_color=C["accent"],
        )
        self.set_auto.pack(anchor="w", padx=14, pady=(10, 6))

        row = ctk.CTkFrame(body, fg_color="transparent")
        row.pack(fill="x", padx=14, pady=(4, 14))
        ghost_btn(row, "Pick repo folder", self.pick_repo).pack(side="left")
        primary_btn(row, "Save settings", self.save_settings).pack(side="right")
        self.settings_note = label(row, "", size=11, color=C["muted"])
        self.settings_note.pack(side="right", padx=10)

        self.refresh_settings()

    def _field(self, parent, name):
        label(parent, name, size=12, color=C["muted"], bold=True).pack(
            anchor="w", padx=14, pady=(8, 2)
        )
        box = entry(parent, width=520)
        box.pack(anchor="w", padx=14)
        return box

    def refresh_settings(self) -> None:
        if not hasattr(self, "set_key"):
            return
        s = self.settings
        for box, key in (
            (self.set_key, "openai_key"),
            (self.set_model, "model"),
            (self.set_url, "base_url"),
            (self.set_repo, "repo_path"),
        ):
            box.delete("0", "end")
            box.insert(0, s.get(key, ""))
        if s.get("auto_run"):
            self.set_auto.select()
        else:
            self.set_auto.deselect()

    def pick_repo(self) -> None:
        path = filedialog.askdirectory()
        if path:
            self.set_repo.delete("0", "end")
            self.set_repo.insert(0, path)

    def save_settings(self) -> None:
        self.settings.update(
            {
                "openai_key": self.set_key.get().strip(),
                "model": self.set_model.get().strip() or "gpt-6-luna",
                "base_url": self.set_url.get().strip() or "http://localhost:3000",
                "repo_path": self.set_repo.get().strip(),
                "auto_run": bool(self.set_auto.get()),
            }
        )
        self.save_state()
        self.ai_model.configure(text=self.settings["model"])
        self.settings_note.configure(text="Saved")
        if self.settings["repo_path"]:
            self.monitor.start(self.settings["repo_path"])
