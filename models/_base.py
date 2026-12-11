"""Helper that turns a sqlite3.Row into one of the dataclass models."""
from dataclasses import fields


def build(cls, row):
    if row is None:
        return None
    data = dict(row)
    names = {f.name for f in fields(cls)}
    return cls(**{k: v for k, v in data.items() if k in names})
