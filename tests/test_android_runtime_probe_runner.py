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


def test_runtime_probe_runner_configures_google_apis_arm64_translation(tmp_path):
    from tools.android_build.run_runtime_probe import (
        configure_testbed_for_arm64_translation,
    )

    gradle_file = tmp_path / "build.gradle.kts"
    gradle_file.write_text(
        'create("minVersion") {\n'
        '    systemImageSource = if (apiLevel >= 30) "aosp_atd" else "default"\n'
        '}\n'
        'create("maxVersion") {\n'
        '    systemImageSource = "aosp_atd"\n'
        '}\n',
        encoding="utf-8",
    )

    configure_testbed_for_arm64_translation(gradle_file)

    result = gradle_file.read_text(encoding="utf-8")
    assert 'systemImageSource = if (apiLevel >= 30) "aosp_atd" else "default"' in result
    assert 'systemImageSource = "google_apis"' in result
    assert 'testedAbi = "arm64-v8a"' in result


def test_runtime_probe_runner_rejects_unexpected_testbed_layout(tmp_path):
    import pytest

    from tools.android_build.run_runtime_probe import (
        ProbeRunnerError,
        configure_testbed_for_arm64_translation,
    )

    gradle_file = tmp_path / "build.gradle.kts"
    gradle_file.write_text('systemImageSource = "google_apis"\n', encoding="utf-8")

    with pytest.raises(ProbeRunnerError, match="expected exactly one"):
        configure_testbed_for_arm64_translation(gradle_file)

def test_runtime_probe_command_checks_native_extension_when_requested():
    command = build_probe_command(
        "python3",
        "/tmp/cpython-android/android.py",
        "/tmp/probe-site-packages",
        native_extension=True,
    )
    assert "import frostwork_native_probe as native" in command[9]
    assert "native_info['compile_minor'] == sys.version_info.minor" in command[9]
    assert "sysconfig.get_config_var('EXT_SUFFIX')" in command[9]



def test_runtime_probe_runner_installs_android_wheel_with_pip(tmp_path):
    command = build_probe_command(
        "python3",
        "/tmp/cpython-android/android.py",
        "/tmp/probe-site-packages",
        native_wheel="/tmp/probe-site-packages/.wheelhouse/frostwork_native_probe-0.1.0-cp314-cp314-android_29_arm64_v8a.whl",
    )
    code = command[9]
    assert "ensurepip.__file__" in code
    assert "pip_bootstrap" in code
    assert "ensurepip.bootstrap" not in code
    assert "from pip._internal.cli.main import main as pip_main" in code
    assert "pip_main([" in code
    assert "sys.modules['frostwork_android_probe'].__file__" in code
    assert "'--platform', 'android_29_arm64_v8a'" in code
    assert "FROSTWORK_ANDROID_WHEEL_PIP_INSTALL=success" in code
    assert "import frostwork_native_probe as native" in code



def test_runtime_probe_runner_installs_android_wheel_with_pip_target_tags():
    command = build_probe_command(
        "python3",
        "/tmp/cpython-android/android.py",
        "/tmp/probe-site-packages",
        native_wheel="/tmp/probe-site-packages/.wheelhouse/frostwork_native_probe-0.1.0-cp314-cp314-android_29_arm64_v8a.whl",
    )
    code = command[9]
    assert "ensurepip.__file__" in code
    assert "pip_bootstrap" in code
    assert "ensurepip.bootstrap" not in code
    assert "from pip._internal.cli.main import main as pip_main" in code
    assert "pip_main([" in code
    assert "sys.modules['frostwork_android_probe'].__file__" in code
    assert "'--platform', 'android_29_arm64_v8a'" in code
    assert "'--python-version', '3.14'" in code
    assert "'--implementation', 'cp', '--abi', 'cp314'" in code
    assert "'--target', probe_site" in code
    assert "'.wheelhouse'" in code
    assert "probe_site, wheel_path" in code
    assert "FROSTWORK_ANDROID_WHEEL_PIP_INSTALL=success" in code
    assert "import frostwork_native_probe as native" in code


def test_runtime_probe_runner_rejects_unexpected_wheel_filename():
    import pytest
    from tools.android_build.run_runtime_probe import ProbeRunnerError

    with pytest.raises(ProbeRunnerError, match="unexpected native wheel filename"):
        build_probe_command(
            "python3",
            "/tmp/cpython-android/android.py",
            "/tmp/probe-site-packages",
            native_wheel="/tmp/not-a-valid-wheel.whl",
        )



def test_runtime_probe_output_requires_android_runtime_marker():
    import pytest

    from tools.android_build.run_runtime_probe import (
        ProbeRunnerError,
        validate_probe_output,
    )

    with pytest.raises(ProbeRunnerError, match="FROSTWORK_ANDROID_RUNTIME_PROBE"):
        validate_probe_output("Android testbed exited with no probe output")


def test_runtime_probe_output_requires_pip_and_native_import_markers():
    import pytest

    from tools.android_build.run_runtime_probe import (
        ProbeRunnerError,
        validate_probe_output,
    )

    runtime = "FROSTWORK_ANDROID_RUNTIME_PROBE={}"
    with pytest.raises(ProbeRunnerError, match="FROSTWORK_ANDROID_WHEEL_PIP_INSTALL"):
        validate_probe_output(
            runtime,
            require_native_extension=True,
            require_wheel_install=True,
        )

    validate_probe_output(
        runtime
        + "\\nFROSTWORK_ANDROID_WHEEL_PIP_INSTALL=success"
        + "\\nFROSTWORK_ANDROID_NATIVE_EXTENSION={}",
        require_native_extension=True,
        require_wheel_install=True,
    )


def test_runtime_probe_runner_installs_and_exercises_pyyaml_wheel():
    command = build_probe_command(
        "python3",
        "/tmp/cpython-android/android.py",
        "/tmp/probe-site-packages",
        package_wheel="/tmp/probe-site-packages/.wheelhouse/pyyaml-6.0.4-cp314-cp314-android_29_arm64_v8a.whl",
    )
    code = command[9]
    assert "pyyaml-6.0.4-cp314-cp314-android_29_arm64_v8a.whl" in code
    assert "FROSTWORK_ANDROID_PYYAML=success" in code
    assert "yaml.CLoader" in code
    assert "yaml.CDumper" in code


def test_runtime_probe_command_checks_native_extension_when_requested_even_without_wheel():
    command = build_probe_command(
        "python3", "/tmp/cpython-android/android.py", "/tmp/probe-site-packages",
        native_extension=True,
    )
    assert "import frostwork_native_probe as native" in command[9]
    assert "FROSTWORK_ANDROID_NATIVE_EXTENSION=" in command[9]


def test_runtime_probe_runner_rejects_unexpected_native_wheel_filename():
    import pytest
    from tools.android_build.run_runtime_probe import ProbeRunnerError
    with pytest.raises(ProbeRunnerError, match="unexpected native wheel filename"):
        build_probe_command(
            "python3", "/tmp/cpython-android/android.py", "/tmp/probe-site-packages",
            native_wheel="/tmp/not-a-valid-wheel.whl",
        )
