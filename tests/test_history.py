import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import common
import update_history as history


class HistoryTests(unittest.TestCase):
    def test_range(self):
        self.assertEqual(list(history.semesters_through("1081")), ["1081"])
        expected = ["1081", "1082", "1091", "1092", "1101", "1102", "1111",
                    "1112", "1121", "1122", "1131", "1132", "1141", "1142", "1151"]
        self.assertEqual(list(history.semesters_through("1151")), expected)
        self.assertEqual(list(history.semesters_through("1161")), expected + ["1152", "1161"])

    def test_only_missing_files_are_fetched(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            folder = root / "history"
            folder.mkdir()
            old = folder / "1082.json"
            old.write_text('[{"semester":"1082"}]')
            html = '<select name="D0"><option value="1091">109上</option></select>'
            with (
                patch.object(history, "DATA_DIR", root),
                patch.object(history, "HISTORY", folder),
                patch.object(history, "make_session", return_value=(Mock(), html)),
                patch.object(history, "fetch_history", side_effect=lambda code: [{"semester": code}]) as fetch,
            ):
                history.main()
                history.main()
                self.assertEqual([c.args[0] for c in fetch.call_args_list], ["1081", "1091"])
            self.assertEqual(old.read_text(), '[{"semester":"1082"}]')
            self.assertEqual(json.loads((root / "semesters.json").read_text()), ["1091", "1082", "1081"])

    def test_wrong_semester_is_rejected(self):
        with (
            patch.object(history, "make_session", return_value=(common.requests.Session(), "")),
            patch.object(history, "query_whole_catalog", return_value=([{"year": "108", "sem": "2"}], 1, "ok")),
            self.assertRaises(ValueError),
        ):
            history.fetch_history("1081")

    def test_incomplete_catalog_is_rejected(self):
        first = ([{}], dict(cur_page=1, total_pages=2, next_url=None))
        with patch.object(common, "parse_page", return_value=first), self.assertRaises(ValueError):
            common._follow_all_pages(Mock(), "", 0)

    def test_wrong_count_is_rejected(self):
        only = ([{}], dict(cur_page=1, total_pages=1, next_url=None))
        with patch.object(common, "parse_page", return_value=only), self.assertRaises(ValueError):
            common._follow_all_pages(Mock(), "2 results found", 0)
