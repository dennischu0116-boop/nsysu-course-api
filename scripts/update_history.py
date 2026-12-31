"""補齊 1081 起缺少的上下學期課程快照，並更新學期清單。"""
import json
from pathlib import Path

from common import detect_current_semester, make_session, query_whole_catalog
from convert_to_json import write_semesters_manifest
from update_current import DATA_DIR, DIR, record_to_json

HISTORY = Path(DATA_DIR) / "history"


def semesters_through(latest):
    for year in range(108, int(latest[:-1]) + 1):
        for term in (1, 2):
            code = f"{year}{term}"
            if code <= latest:
                yield code


def fetch_history(code):
    session, _ = make_session(historical=True)
    with session:
        rows, _, status = query_whole_catalog(
            session, code, max_retries=8, delay=0.8,
            captcha_tmp=Path(DIR) / "_history.png", historical=True,
        )
    if status != "ok" or not rows:
        raise RuntimeError(f"{code}: no history returned ({status})")
    if any(r["year"] + r["sem"] != code for r in rows):
        raise ValueError(f"{code}: unexpected semester in history")
    for row in rows:
        row["remarks"] = " / ".join(row["remarks"].splitlines())
    return [record_to_json(row, code) for row in rows]


def fill_missing(latest):
    for code in semesters_through(latest):
        path = HISTORY / f"{code}.json"
        if path.exists():
            continue
        records = fetch_history(code)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(records, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        tmp.replace(path)
        print(f"{code}: {len(records)} courses")


def main():
    session, html = make_session()
    session.close()
    latest = detect_current_semester(html)
    HISTORY.mkdir(parents=True, exist_ok=True)
    try:
        fill_missing(latest)
    finally:
        write_semesters_manifest(HISTORY, DATA_DIR)


if __name__ == "__main__":
    main()
