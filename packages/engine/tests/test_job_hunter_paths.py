"""Emiliano finds the job hunter app (Eagle) under its new and old names."""

import pytest

from emiliano.server.app import find_job_hunter


def make_app(root, folder, *exes):
    release = root / folder / "src-tauri" / "target" / "release"
    release.mkdir(parents=True)
    (root / folder / "server.py").touch()
    for exe in exes:
        (release / exe).touch()


@pytest.mark.parametrize("folder", ["eagle", "emiliano-job-hunter"])
def test_prefers_the_current_executable(tmp_path, folder):
    make_app(tmp_path, folder, "eagle.exe", "emiliano-job-hunter.exe")
    jh_dir, exe = find_job_hunter(tmp_path)
    assert jh_dir == tmp_path / folder
    assert exe.name == "eagle.exe" and exe.exists()


def test_falls_back_to_the_old_executable(tmp_path):
    make_app(tmp_path, "emiliano-job-hunter", "emiliano-job-hunter.exe")
    assert find_job_hunter(tmp_path)[1].name == "emiliano-job-hunter.exe"


def test_missing_app_is_reported_as_not_installed(tmp_path):
    jh_dir, exe = find_job_hunter(tmp_path)
    assert not jh_dir.exists() and not exe.exists()
