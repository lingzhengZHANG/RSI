"""数据源适配器：本机读本地文件，后续可替换为 OBS / API / 队列。"""

import json
from pathlib import Path


def read_jsonl(path):
    path = Path(path)
    if not path.exists():
        return []
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def write_jsonl(path, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_reports(reports_dir):
    reports_dir = Path(reports_dir)
    if not reports_dir.exists():
        return []
    reports = []
    for p in sorted(reports_dir.glob("*.json")):
        with p.open("r", encoding="utf-8") as f:
            data = json.load(f)
        data["_source_path"] = str(p)
        reports.append(data)
    return reports


def read_manifest(path):
    return read_jsonl(path)


def read_feedback(path):
    return read_jsonl(path)


class LocalManifestSource:
    """本机数据源：只读本地清单与报告。"""

    def __init__(self, manifest_path, reports_dir):
        self.manifest = read_manifest(manifest_path)
        self.reports = read_reports(reports_dir)

    def list_badcases(self):
        return [r for r in self.manifest if r.get("outcome", "badcase") == "badcase"]

    def list_passes(self):
        return [r for r in self.manifest if r.get("outcome") == "pass"]

    def load_reports(self):
        return self.reports
