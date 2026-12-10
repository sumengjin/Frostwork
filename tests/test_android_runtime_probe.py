from types import SimpleNamespace

from tools.android_build.probe_runtime import collect_runtime_facts


def fake_runtime(*, machine="aarch64", target="android-29-arm64_v8a", soabi="cpython-314-aarch64-linux-android"):
    sys_module = SimpleNamespace(
        version_info=(3, 14, 11),
        implementation=SimpleNamespace(name="cpython", cache_tag="cpython-314"),
        platform="linux",
        abiflags="",
    )
    values = {
        "SOABI": soabi,
        "EXT_SUFFIX": ".cpython-314-aarch64-linux-android.so",
        "LDLIBRARY": "libpython3.14.so",
        "MULTIARCH": "aarch64-linux-android",
        "LIBDIR": "/lib",
        "Py_ENABLE_SHARED": 1,
        "CC": "aarch64-linux-android29-clang",
        "CXX": "aarch64-linux-android29-clang++",
        "LDSHARED": "clang -shared",
        "CFLAGS": "-fPIC",
        "LDFLAGS": "",
        "ANDROID_API_LEVEL": 29,
        "ANDROID_API": None,
    }
    sysconfig_module = SimpleNamespace(
        get_platform=lambda: target,
        get_config_var=lambda key: values.get(key),
    )
    platform_module = SimpleNamespace(machine=lambda: machine)
    return sys_module, sysconfig_module, platform_module


def test_runtime_probe_reports_exact_android_cpython_abi():
    modules = fake_runtime()
    result = collect_runtime_facts(
        sys_module=modules[0],
        sysconfig_module=modules[1],
        platform_module=modules[2],
    )

    assert result["runtime"]["version"] == "3.14.11"
    assert result["runtime"]["soabi"] == "cpython-314-aarch64-linux-android"
    assert result["runtime"]["android_api_level"] == 29
    assert result["validation"]["passed"] is True
    assert result["validation"]["errors"] == []


def test_runtime_probe_does_not_certify_missing_soabi():
    modules = fake_runtime(soabi=None)
    result = collect_runtime_facts(
        sys_module=modules[0],
        sysconfig_module=modules[1],
        platform_module=modules[2],
    )

    assert result["validation"]["passed"] is False
    assert "soabi_present" in result["validation"]["errors"]


def test_runtime_probe_rejects_host_platform_and_wrong_architecture():
    modules = fake_runtime(machine="x86_64", target="linux-x86_64")
    result = collect_runtime_facts(
        sys_module=modules[0],
        sysconfig_module=modules[1],
        platform_module=modules[2],
    )

    assert result["validation"]["passed"] is False
    assert "android_platform" in result["validation"]["errors"]
    assert "arm64" in result["validation"]["errors"]
