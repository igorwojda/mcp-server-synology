"""File Station long-running tasks and downloads, offline.

A copy, move or delete that outlives the wait must keep running and be
reported as still running: stopping it half way leaves a partial tree.
"""

import json

import pytest

from filestation.synology_filestation import SynologyFileStation, TaskStillRunningError
from tool_result import exception_result


def make_client():
    return SynologyFileStation("https://nas.example.com:5001", "SID", syno_token="TOKEN")


class TaskDSM:
    """Records every DSM call; status keeps answering `finished`."""

    def __init__(self, finished=False, error=None):
        self.calls = []
        self.finished = finished
        self.error = error

    def __call__(self, api, version, method, **params):
        self.calls.append((api, method, params))
        if method == "start":
            return {"taskid": "T1"}
        if method == "status":
            status = {"finished": self.finished}
            if self.error is not None:
                status["error"] = self.error
            return status
        return {}

    def methods(self):
        return [method for _, method, _ in self.calls]


@pytest.fixture
def no_sleep(monkeypatch):
    monkeypatch.setattr("filestation.synology_filestation.time.sleep", lambda _s: None)


def file_station(monkeypatch, dsm, *, wait=0.05, info=None):
    fs = make_client()
    fs.LONG_TASK_WAIT = wait
    monkeypatch.setattr(fs, "_make_request", dsm)
    info = info or {"type": "file", "size": 3}
    monkeypatch.setattr(fs, "get_file_info", lambda path: dict(info, path=path))
    monkeypatch.setattr(fs, "_is_directory", lambda path: path == "/share/dest")
    monkeypatch.setattr(fs, "_path_exists", lambda path: False)
    return fs


class TestTasksThatOutliveTheWait:
    def test_delete_is_reported_running_and_not_stopped(self, monkeypatch, no_sleep):
        dsm = TaskDSM(finished=False)
        fs = file_station(monkeypatch, dsm)

        with pytest.raises(TaskStillRunningError, match="not stopped"):
            fs.delete("/share/dir/file.txt")

        assert "stop" not in dsm.methods()

    @pytest.mark.parametrize("method", ["move_file", "copy_file"])
    def test_copy_and_move_are_reported_running_and_not_stopped(
        self, monkeypatch, no_sleep, method
    ):
        dsm = TaskDSM(finished=False)
        fs = file_station(monkeypatch, dsm)

        with pytest.raises(TaskStillRunningError, match="do not repeat"):
            getattr(fs, method)("/share/src/file.txt", "/share/dest")

        assert "stop" not in dsm.methods()

    def test_still_running_maps_to_its_own_code(self):
        result = exception_result("file_delete", TaskStillRunningError("still deleting"))

        assert result.is_error is True
        assert result.structured_content["error"]["code"] == "operation_still_running"

    def test_delete_reports_a_task_error(self, monkeypatch, no_sleep):
        dsm = TaskDSM(finished=True, error={"code": 900})
        fs = file_station(monkeypatch, dsm)

        with pytest.raises(Exception, match="Delete failed"):
            fs.delete("/share/dir/file.txt")


class TestRunTask:
    def test_a_failing_poll_stops_the_task(self, monkeypatch, no_sleep):
        fs = make_client()
        calls = []

        def dsm(api, version, method, **params):
            calls.append(method)
            if method == "start":
                return {"taskid": "T9"}
            if method == "status":
                raise ConnectionError("NAS went away")
            return {}

        monkeypatch.setattr(fs, "_make_request", dsm)

        with pytest.raises(ConnectionError):
            fs._run_task("SYNO.FileStation.DirSize", "2", {"path": "[\"/share\"]"}, 5.0)

        assert calls[-1] == "stop"


def json_download(monkeypatch, body, *, reported_size):
    from tests.test_file_station_binary_copy import DownloadResponse

    fs = make_client()
    monkeypatch.setattr(
        fs, "get_file_info", lambda path: {"path": path, "type": "file", "size": reported_size}
    )
    sent = {}

    def fake_get(url, params=None, **kwargs):
        sent.update(params)
        return DownloadResponse(body, content_type="application/json")

    monkeypatch.setattr("filestation.synology_filestation.requests.get", fake_get)
    return fs, sent


class TestJsonFiles:
    def test_a_json_file_is_read_as_content(self, monkeypatch):
        body = json.dumps({"success": False, "note": "this is file content"}).encode()
        fs, sent = json_download(monkeypatch, body, reported_size=len(body))

        assert fs.get_file_content("/share/conf/settings.json") == body.decode()
        assert sent["mode"] == "download"

    def test_a_dsm_error_envelope_is_reported(self, monkeypatch):
        body = b'{"success": false, "error": {"code": 408}}'
        fs, _ = json_download(monkeypatch, body, reported_size=5000)

        with pytest.raises(Exception, match="Synology API error: 408"):
            fs.get_file_content("/share/conf/settings.json")


class TestArchiveTasksAreNotStopped:
    """Extract and Compress write: stopping them half way leaves a partial tree."""

    def _client(self, monkeypatch, status):
        fs = make_client()
        fs.TASK_POLL_INTERVAL = 0
        calls = []

        def dsm(api, version, method, **params):
            calls.append(method)
            if method == "start":
                return {"taskid": "T5"}
            if method == "status":
                return status()
            return {}

        monkeypatch.setattr(fs, "_make_request", dsm)
        return fs, calls

    def test_an_extract_past_its_wait_is_reported_running(self, monkeypatch, no_sleep):
        fs, calls = self._client(monkeypatch, lambda: {"finished": False})

        with pytest.raises(TaskStillRunningError, match="not stopped"):
            fs._run_task("SYNO.FileStation.Extract", "2", {}, 0.0, writes=True)

        assert "stop" not in calls

    def test_a_failed_poll_leaves_an_extract_running(self, monkeypatch, no_sleep):
        def status():
            raise ConnectionError("NAS went away")

        fs, calls = self._client(monkeypatch, status)

        with pytest.raises(ConnectionError):
            fs._run_task("SYNO.FileStation.Extract", "2", {}, 5.0, writes=True)

        assert "stop" not in calls

    def test_archive_tools_run_as_writes(self, monkeypatch):
        fs = make_client()
        seen = []
        monkeypatch.setattr(
            fs, "_run_task", lambda api, version, params, timeout, writes=False: seen.append(writes)
        )
        monkeypatch.setattr(fs, "_path_exists", lambda path: False)

        fs.archive_extract("/share/a.zip", "/share/out")
        fs.archive_compress(["/share/in"], "/share/b.zip")

        assert seen == [True, True]


def test_a_trash_move_still_running_is_not_reported_as_a_verification_failure(monkeypatch):
    import trash

    class StillMoving:
        def get_file_info(self, path):
            return {"path": path, "type": "file"}

        def move_file(self, source, destination):
            raise TaskStillRunningError("still moving")

    monkeypatch.setattr(trash, "_ensure_dir", lambda fs, parent, name: f"{parent}/{name}")

    with pytest.raises(TaskStillRunningError):
        trash.soft_delete(StillMoving(), "/share/dir/file.txt", trash.TrashPolicy("auto", "#trash"))
