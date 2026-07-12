import json
import os
from datetime import datetime
from typing import List, Optional

DATA_DIR = os.path.join(os.path.expanduser("~"), ".pomodoro_tracker")
TASKS_FILE = os.path.join(DATA_DIR, "tasks.json")
SESSIONS_FILE = os.path.join(DATA_DIR, "sessions.json")


def _ensure_data_dir():
    os.makedirs(DATA_DIR, exist_ok=True)


def _load_json(filepath: str) -> dict:
    if os.path.exists(filepath):
        with open(filepath, "r") as f:
            return json.load(f)
    return {}


def _save_json(filepath: str, data: dict):
    _ensure_data_dir()
    with open(filepath, "w") as f:
        json.dump(data, f, indent=2, default=str)


def load_tasks() -> List[dict]:
    data = _load_json(TASKS_FILE)
    return data.get("tasks", [])


def save_tasks(tasks: List[dict]):
    _save_json(TASKS_FILE, {"tasks": tasks})


def add_task(title: str) -> dict:
    tasks = load_tasks()
    task = {
        "id": len(tasks) + 1,
        "title": title,
        "completed": False,
        "pomodoros": 0,
        "created_at": datetime.now().isoformat(),
    }
    tasks.append(task)
    save_tasks(tasks)
    return task


def complete_task(task_id: int) -> Optional[dict]:
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            task["completed"] = True
            save_tasks(tasks)
            return task
    return None


def delete_task(task_id: int) -> bool:
    tasks = load_tasks()
    original_len = len(tasks)
    tasks = [t for t in tasks if t["id"] != task_id]
    if len(tasks) < original_len:
        save_tasks(tasks)
        return True
    return False


def increment_pomodoro(task_id: int) -> Optional[dict]:
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            task["pomodoros"] = task.get("pomodoros", 0) + 1
            save_tasks(tasks)
            return task
    return None


def save_session(task_id: int, duration: int, session_type: str):
    data = _load_json(SESSIONS_FILE)
    sessions = data.get("sessions", [])
    sessions.append({
        "task_id": task_id,
        "duration": duration,
        "type": session_type,
        "timestamp": datetime.now().isoformat(),
    })
    _save_json(SESSIONS_FILE, {"sessions": sessions})


def get_task(task_id: int) -> Optional[dict]:
    tasks = load_tasks()
    for task in tasks:
        if task["id"] == task_id:
            return task
    return None
