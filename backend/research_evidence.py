"""Serve selected saved notebook evidence as PNGs or structured table data."""

from base64 import b64decode
from functools import lru_cache
from hashlib import sha256
from html.parser import HTMLParser
from pathlib import Path
import json
import re

from fastapi import APIRouter, HTTPException, Response


router = APIRouter(prefix="/research", tags=["research evidence"])
BACKEND = Path(__file__).resolve().parent
NOTEBOOKS = BACKEND.parent / "notebooks/component_1"
CATALOGUE = json.loads((BACKEND / "research_catalogue.json").read_text(encoding="utf-8"))
STAGES = {stage["id"]: stage for stage in CATALOGUE}
EVIDENCE = {item["id"]: (stage["notebook"], item)
            for stage in CATALOGUE for item in stage["evidence"]}
LOCAL_PATH = re.compile(r"(?:[A-Za-z]:[\\/]|\\\\|/(?:home|Users|mnt|tmp|var)/)", re.IGNORECASE)
SAVED_LABEL = "Saved notebook evidence. Independent linkage to the current publication was not established."


class SavedTable(HTMLParser):
    """Read pandas table cells as text. Ignore all markup outside cell structure."""

    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = None
        self.cell = None
        self.in_table = False
        self.finished = False
        self.hidden = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self.hidden += 1
        if self.hidden or self.finished:
            return
        if tag == "table":
            self.in_table = True
        elif self.in_table and tag == "tr":
            self.row = []
        elif self.row is not None and tag in ("td", "th"):
            attributes = dict(attrs)
            self.cell = {"text": "", "header": tag == "th"}
            for field in ("rowspan", "colspan"):
                value = attributes.get(field, "1")
                self.cell[field] = min(100, max(1, int(value))) if value and value.isdecimal() else 1
        elif tag == "br" and self.cell is not None:
            self.cell["text"] += " "

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self.hidden = max(0, self.hidden - 1)
            return
        if self.hidden or self.finished:
            return
        if tag in ("td", "th") and self.cell is not None:
            text = " ".join(self.cell["text"].split())
            self.cell["text"] = "Local path withheld" if LOCAL_PATH.search(text) else text
            self.row.append(self.cell)
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.row:
                self.rows.append(self.row)
            self.row = None
        elif tag == "table" and self.in_table:
            self.in_table = False
            self.finished = True

    def handle_data(self, data):
        if self.cell is not None and not self.hidden:
            self.cell["text"] += data


def fingerprint(value):
    return sha256(value.encode("utf-8")).hexdigest()


@lru_cache(maxsize=8)
def saved_notebook(name, signature):
    path = NOTEBOOKS / name
    raw = path.read_bytes()
    stat = path.stat()
    if (stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns) != signature:
        raise HTTPException(409, "Notebook changed while evidence was being read. Retry the request.")
    return json.loads(raw)


def saved_output(name, selector):
    try:
        stat = (NOTEBOOKS / name).stat()
        notebook = saved_notebook(name, (stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns))
    except (OSError, ValueError) as exc:
        raise HTTPException(503, "Saved notebook evidence is unavailable.") from exc

    # Early notebooks have no native cell ID, so use an exact source fingerprint.
    cell_id = selector["cell_id"]
    matches = [cell for cell in notebook["cells"] if cell.get("cell_type") == "code" and
               (cell.get("id") == cell_id if cell_id else
                fingerprint("".join(cell["source"])) == selector["source_sha256"])]
    if len(matches) != 1 or fingerprint("".join(matches[0]["source"])) != selector["source_sha256"]:
        raise HTTPException(409, "The saved evidence cell changed. Review the catalogue selector.")
    cell = matches[0]
    try:
        if cell["execution_count"] is None:
            raise KeyError("No saved execution")
        data = cell["outputs"][selector["output"]]["data"][selector["mime"]]
        value = "".join(data)
    except (KeyError, IndexError, TypeError) as exc:
        raise HTTPException(409, "The selected saved output is missing. Review the catalogue selector.") from exc
    if fingerprint(value) != selector["output_sha256"]:
        raise HTTPException(409, "The selected saved output changed. Review the catalogue selector.")
    return value


@router.get("/stages")
def research_stages():
    return {"stages": [{"id": stage["id"], "title": stage["title"], "objective": stage["objective"]}
                       for stage in CATALOGUE]}


@router.get("/stages/{stage_id}")
def research_stage(stage_id: str):
    if stage_id not in STAGES:
        raise HTTPException(404, "Unknown research stage.")
    stage = STAGES[stage_id]
    return {**stage, "evidence": [
        {"id": item["id"], "label": item["label"], "kind": "figure" if item["mime"] == "image/png" else "table",
         "provenance": {"notebook": stage["notebook"], "cell_number": item["cell_number"],
                        "cell_id": item["cell_id"] or f"source-sha256:{item['source_sha256']}",
                        "output_number": item["output"] + 1, "output_sha256": item["output_sha256"],
                        "label": SAVED_LABEL}}
        for item in stage["evidence"]
    ]}


@router.get("/evidence/{evidence_id}")
def research_evidence(evidence_id: str):
    if evidence_id not in EVIDENCE:
        raise HTTPException(404, "Unknown evidence item.")
    name, selector = EVIDENCE[evidence_id]
    value = saved_output(name, selector)
    if selector["mime"] == "image/png":
        try:
            png = b64decode("".join(value.split()), validate=True)
        except ValueError as exc:
            raise HTTPException(409, "The selected saved figure is unreadable.") from exc
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise HTTPException(409, "The selected saved figure is unreadable.")
        return Response(png, media_type="image/png", headers={"X-Content-Type-Options": "nosniff"})
    parser = SavedTable()
    parser.feed(value)
    parser.close()
    if not parser.finished or not parser.rows:
        raise HTTPException(409, "The selected saved table is unreadable.")
    return {"kind": "table", "rows": parser.rows}
