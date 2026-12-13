
from dataclasses import dataclass, asdict
import json


ALLOWED_OBJECTS = {
    "cup",
    "bottle",
    "book",
    "box",
}

ALLOWED_LOCATIONS = {
    "kitchen",
    "living_room",
    "bedroom",
    "dining_room",
    "user",
}


@dataclass
class FetchTask:
    action: str
    object: str
    source_location: str
    destination: str

    def validate(self):
        if self.action != "fetch_and_deliver":
            raise ValueError("Unsupported action")

        if self.object not in ALLOWED_OBJECTS:
            raise ValueError(f"Unsupported object: {self.object}")

        if self.source_location not in ALLOWED_LOCATIONS:
            raise ValueError("Unknown source location")

        if self.destination != "user":
            raise ValueError("Unsupported destination")

        return True

    def to_json(self):
        self.validate()
        return json.dumps(asdict(self))
