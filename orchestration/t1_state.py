import json
import hashlib
import uuid
from pathlib import Path
from datetime import datetime, timezone


def now():
    return datetime.now(timezone.utc).isoformat()


def trial_key(row):
    return (
        f"N{int(row['cranes']):02d}_"
        f"{row['scenario']}_"
        f"R{int(row['repetition']):02d}"
    )


def plan_fingerprint(folder):
    folder = Path(folder)
    digest = hashlib.sha256()

    paths = [folder / "manifest.csv"]
    paths += sorted(folder.glob("*.yaml"))

    for path in paths:
        digest.update(path.name.encode())
        digest.update(path.read_bytes())

    return digest.hexdigest()


class CampaignState:

    def __init__(self, path, fingerprint):

        self.path = Path(path)

        if self.path.exists():
            self.data = json.loads(self.path.read_text())

            if self.data["fingerprint"] != fingerprint:
                raise ValueError(
                    "Parametres modifies depuis le debut de T1"
                )
        else:
            self.data = {
                "campaign": "T1",
                "fingerprint": fingerprint,
                "created_at": now(),
                "attempts": []
            }

    def save(self):

        self.path.parent.mkdir(parents=True, exist_ok=True)

        tmp = self.path.with_suffix(".tmp")

        tmp.write_text(json.dumps(self.data, indent=4))

        tmp.replace(self.path)

    def valid_keys(self):
        return {
            item["trial_id"]
            for item in self.data["attempts"]
            if item["status"] == "valid"
        }

    def pending(self, plan):
        completed = self.valid_keys()

        return [
            row for row in plan
            if trial_key(row) not in completed
        ]

    def start(self, row, run_dir):

        key = trial_key(row)

        if key in self.valid_keys():
            raise ValueError("Essai deja valide")

        if any(a["status"] == "running"
               for a in self.data["attempts"]):
            raise RuntimeError("Une tentative est encore active")

        attempt = {
            "attempt_id": uuid.uuid4().hex,
            "trial_id": key,
            "run_dir": str(run_dir),
            "status": "running",
            "started_at": now(),
            "finished_at": None,
            "error": None
        }

        self.data["attempts"].append(attempt)
        self.save()

        return attempt

    def finish(self, attempt_id, status, error=None):

        if status not in ("valid", "failed", "interrupted"):
            raise ValueError("Statut incorrect")

        for attempt in self.data["attempts"]:
            if attempt["attempt_id"] == attempt_id:

                if attempt["status"] != "running":
                    raise ValueError("Tentative deja terminee")

                attempt["status"] = status
                attempt["finished_at"] = now()
                attempt["error"] = error

                self.save()
                return

        raise ValueError("Tentative introuvable")
