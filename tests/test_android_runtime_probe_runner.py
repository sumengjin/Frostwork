from tools.android_build.run_runtime_probe import build_probe_command


def test_runtime_probe_runner_uses_official_android_testbed_and_exact_probe():
    command = build_probe_command(
        "python3",
        "/tmp/cpython-android/android.py",
        "/tmp/probe-site-packages",
    )

    assert command[:6] == [
        "python3",
        "/tmp/cpython-android/android.py",
        "test",
        "--managed",
        "maxVersion",
        "--site-packages",
    ]
    assert command[6] == "/tmp/probe-site-packages"
    assert command[7] == "--"
    assert command[8] == "-c"
    assert "collect_runtime_facts" in command[9]
    assert "FROSTWORK_ANDROID_RUNTIME_PROBE=" in command[9]
    assert "result['validation']['passed']" in command[9]
