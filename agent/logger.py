import json
from datetime import datetime, timezone


class EventLogger:
    def __init__(self, path, secrets=()):
        self.path = path
        self.secrets = [secret for secret in secrets if secret]
        path.parent.mkdir(parents=True, exist_ok=True)

    def write(self, event, **fields):
        record = {"time": datetime.now(timezone.utc).isoformat(), "event": event, **fields}
        text = json.dumps(record, ensure_ascii=False, default=str)
        for secret in self.secrets:
            text = text.replace(json.dumps(secret, ensure_ascii=False)[1:-1], "[REDACTED]")
            text = text.replace(secret, "[REDACTED]")
        with self.path.open("a", encoding="utf-8") as output:
            output.write(text + "\n")
