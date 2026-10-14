import hashlib
import json
import sqlite3
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Candidate(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    id: str = Field(min_length=1, max_length=64, pattern=r"^[a-zA-Z0-9_-]+$")
    action: Literal["observe", "pause"]
    reason: str = Field(min_length=1, max_length=500)


class Proposal(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tasks: list[Candidate] = Field(min_length=1, max_length=2)

    @model_validator(mode="after")
    def unique_tasks(self):
        if len({task.id for task in self.tasks}) != len(self.tasks):
            raise ValueError("Duplicate candidate IDs")
        if len({task.action for task in self.tasks}) != len(self.tasks):
            raise ValueError("Duplicate candidate actions")
        return self


class TaskState(StrEnum):
    Planned = "Planned"
    Queued = "Queued"
    InProgress = "InProgress"
    Completed = "Completed"
    Blocked = "Blocked"
    Failed = "Failed"


class TaskManager:
    def __init__(self, path):
        self.connection = sqlite3.connect(path)
        self.connection.execute("CREATE TABLE IF NOT EXISTS commands (fingerprint TEXT PRIMARY KEY)")
        self.connection.execute("CREATE TABLE IF NOT EXISTS tasks (id TEXT PRIMARY KEY, state TEXT NOT NULL)")
        self.connection.commit()

    def status(self, task_id, state):
        with self.connection:
            self.connection.execute("INSERT INTO tasks VALUES (?, ?) ON CONFLICT(id) DO UPDATE SET state=excluded.state",
                                    (task_id, state.value))

    def claim(self, action, state):
        payload = [action, state.save_name, state.cycle]
        fingerprint = hashlib.sha256(json.dumps(payload, ensure_ascii=False).encode()).hexdigest()
        try:
            with self.connection:
                self.connection.execute("INSERT INTO commands VALUES (?)", (fingerprint,))
        except sqlite3.IntegrityError:
            return False
        return True

    def close(self):
        self.connection.close()
