"""Folder size, MD5, archives, thumbnails and sharing links (File Station API guide)."""

import asyncio
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import mcp.types as types
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from filestation import SynologyFileStation  # noqa: E402
from paths import admit_write  # noqa: E402
from tool_policy import Risk, risk_for  # noqa: E402
from tool_result import payload_of  # noqa: E402
from tools import ALL_TOOLS  # noqa: E402

SPECS = {spec.name: spec for spec in ALL_TOOLS}


def fs():
    return SynologyFileStation("http://nas.test:5000", "sid")


class FakeApi:
    """Records File Station calls and answers from a script per (api, method)."""

    def __init__(self, answers):
        self.answers = {key: list(value) for key, value in answers.items()}
        self.calls = []

    def __call__(self, api, version, method, use_post=False, **params):
        self.calls.append((api, method, params))
        queue = self.answers.get((api, method), [{}])
        return queue.pop(0) if len(queue) > 1 else queue[0]


class TestTasks:
    def test_folder_size_polls_until_finished(self):
        api = FakeApi(
            {
                ("SYNO.FileStation.DirSize", "start"): [{"taskid": "T1"}],
                ("SYNO.FileStation.DirSize", "status"): [
                    {"finished": False},
                    {"finished": True, "total_size": 42, "num_file": 3, "num_dir": 1},
                ],
            }
        )
        client = fs()
        client.TASK_POLL_INTERVAL = 0
        with patch.object(client, "_make_request", api):
            result = client.folder_size(["/media/a", "media/b/"])
        assert result == {
            "success": True,
            "paths": ["/media/a", "/media/b"],
            "total_size": 42,
            "num_file": 3,
            "num_dir": 1,
        }
        start = api.calls[0]
        assert json.loads(start[2]["path"]) == ["/media/a", "/media/b"]
        assert api.calls[1][2]["taskid"] == '"T1"'

    def test_task_is_stopped_at_the_deadline(self):
        api = FakeApi(
            {
                ("SYNO.FileStation.MD5", "start"): [{"taskid": "T2"}],
                ("SYNO.FileStation.MD5", "status"): [{"finished": False}],
            }
        )
        client = fs()
        client.TASK_POLL_INTERVAL = 0
        with patch.object(client, "_make_request", api), pytest.raises(TimeoutError):
            client.file_md5("/media/big.iso", timeout=0)
        assert ("SYNO.FileStation.MD5", "stop", {"taskid": '"T2"'}) in api.calls

    def test_md5_result(self):
        api = FakeApi(
            {
                ("SYNO.FileStation.MD5", "start"): [{"taskid": "T3"}],
                ("SYNO.FileStation.MD5", "status"): [{"finished": True, "md5": "abc"}],
            }
        )
        client = fs()
        with patch.object(client, "_make_request", api):
            assert client.file_md5("/media/x")["md5"] == "abc"


class TestArchives:
    def test_compress_refuses_an_existing_archive(self):
        client = fs()
        with patch.object(client, "_path_exists", return_value=True), patch.object(
            client, "_make_request"
        ) as request:
            with pytest.raises(FileExistsError):
                client.archive_compress(["/media/a"], "/media/a.zip")
        request.assert_not_called()

    def test_compress_sends_documented_parameters(self):
        api = FakeApi(
            {
                ("SYNO.FileStation.Compress", "start"): [{"taskid": "T4"}],
                ("SYNO.FileStation.Compress", "status"): [{"finished": True}],
            }
        )
        client = fs()
        with patch.object(client, "_path_exists", return_value=False), patch.object(
            client, "_make_request", api
        ):
            client.archive_compress(["/media/a"], "/media/a.7z", archive_format="7z", level="best")
        params = api.calls[0][2]
        assert params["format"] == "7z" and params["level"] == "best"
        assert json.loads(params["dest_file_path"]) == "/media/a.7z"

    def test_extract_sends_booleans_as_json(self):
        api = FakeApi(
            {
                ("SYNO.FileStation.Extract", "start"): [{"taskid": "T5"}],
                ("SYNO.FileStation.Extract", "status"): [{"finished": True}],
            }
        )
        client = fs()
        with patch.object(client, "_make_request", api):
            client.archive_extract("/media/a.zip", "/media/out", overwrite=True)
        params = api.calls[0][2]
        assert params["overwrite"] == "true"
        assert params["keep_dir"] == "true"
        assert params["create_subfolder"] == "false"

    def test_extract_overwrite_is_destructive(self):
        spec = SPECS["archive_extract"]
        assert risk_for(spec.annotations, spec.name, {}) is Risk.ADDITIVE
        assert risk_for(spec.annotations, spec.name, {"overwrite": True}) is Risk.DESTRUCTIVE

    def test_write_paths_are_admitted(self):
        roots = ["/media/library"]
        assert admit_write(
            "archive_extract", {"dest_folder_path": "/media/library/x"}, roots
        ) == {"dest_folder_path": "/media/library/x"}
        with pytest.raises(ValueError):
            admit_write("archive_compress", {"dest_file_path": "/other/a.zip"}, roots)
        with pytest.raises(ValueError):
            admit_write("archive_compress", {"dest_file_path": "/media"}, None)


class TestSharing:
    def test_create_drops_qr_codes_and_reports_failures(self):
        answer = {
            "links": [
                {"id": "a", "url": "http://x/a", "path": "/media/a", "qrcode": "AAAA", "error": 0},
                {"path": "/media/b", "error": 408},
            ]
        }
        client = fs()
        with patch.object(client, "_make_request", return_value=answer):
            result = client.share_link_create(["/media/a", "/media/b"], date_expired="2027-01-31")
        assert result["success"] is False
        assert all("qrcode" not in link for link in result["items"])
        assert result["failed"] == [{"path": "/media/b", "error": 408}]

    def test_create_quotes_dates(self):
        client = fs()
        with patch.object(client, "_make_request", return_value={"links": []}) as request:
            client.share_link_create(["/media/a"], password="pw", date_expired="2027-01-31")
        params = request.call_args.kwargs
        assert params["date_expired"] == '"2027-01-31"'
        assert params["password"] == '"pw"'

    def test_password_longer_than_dsm_allows_is_refused(self):
        with pytest.raises(ValueError):
            fs().share_link_create(["/media/a"], password="x" * 17)

    def test_share_link_create_is_destructive(self):
        assert SPECS["share_link_create"].annotations.destructive_hint is True


class TestThumbnail:
    def test_handler_returns_image_content(self):
        from mcp_server import SynologyMCPServer

        server = SynologyMCPServer()
        client = MagicMock()
        client.thumbnail.return_value = {
            "path": "/photo/a.jpg",
            "size": "small",
            "mime_type": "image/jpeg",
            "data": "AAAA",
        }

        async def filestation_for(arguments, base_url=None):
            return "http://nas.test:5000", client

        server._filestation_for = filestation_for
        outcome = asyncio.run(server._handle_file_thumbnail({"path": "/photo/a.jpg", "size": "small"}))
        payload, _, extras = payload_of(outcome)
        assert payload["mime_type"] == "image/jpeg"
        assert isinstance(extras[0], types.ImageContent)

    def test_unknown_size_is_refused(self):
        with pytest.raises(ValueError):
            fs().thumbnail("/photo/a.jpg", size="huge")


class TestListing:
    def test_page_reports_total_and_passes_filters(self):
        answer = {"total": 250, "offset": 100, "files": [{"name": "a", "path": "/m/a", "isdir": False}]}
        client = fs()
        with patch.object(client, "_make_request", return_value=answer) as request:
            page = client.list_directory_page("/m", offset=100, limit=1, sort_by="mtime", pattern="*.pdf", filetype="file")
        assert page["total"] == 250 and page["offset"] == 100
        assert page["items"][0]["type"] == "file"
        params = request.call_args.kwargs
        assert params["sort_by"] == "mtime" and params["pattern"] == "*.pdf" and params["filetype"] == "file"

    def test_bad_sort_key_is_refused(self):
        with pytest.raises(ValueError):
            fs().list_directory_page("/m", sort_by="color")
