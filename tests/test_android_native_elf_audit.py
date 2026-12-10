import pytest

from tools.android_build.audit_native_elf import ElfAuditError, audit_native_elf


def _fixtures(*, dynamic_extra="", header_extra="", program_extra=""):
    header = """Class: ELF64
Data: 2's complement, little endian
Type: DYN (Shared object file)
Machine: AArch64
Start of section headers: 4096
Number of section headers: 24
""" + header_extra
    dynamic = """ 0x000000000000000e (SONAME) Library soname: [frostwork_native_probe.cpython-314-aarch64-linux-android.so]
 0x0000000000000001 (NEEDED) Shared library: [libpython3.14.so]
 0x0000000000000001 (NEEDED) Shared library: [libc.so]
""" + dynamic_extra
    program = """  LOAD 0x000000 0x0000000000000000 0x0000000000000000 0x001000 0x001000 R 0x4000
  LOAD 0x001000 0x0000000000004000 0x0000000000004000 0x001000 0x001000 R E 0x4000
  LOAD 0x002000 0x0000000000008000 0x0000000000008000 0x001000 0x001000 RW 0x4000
""" + program_extra
    symbols = """Symbol table '.dynsym' contains 3 entries:
   Num:    Value          Size Type    Bind   Vis      Ndx Name
     0: 0000000000000000     0 NOTYPE  LOCAL  DEFAULT  UND
     1: 0000000000000000     0 FUNC    GLOBAL DEFAULT  UND PyModule_Create2
     2: 0000000000000000     0 FUNC    GLOBAL DEFAULT  UND puts
"""
    return header, dynamic, program, symbols


def _audit(dynamic_extra="", header_extra="", program_extra=""):
    header, dynamic, program, symbols = _fixtures(
        dynamic_extra=dynamic_extra,
        header_extra=header_extra,
        program_extra=program_extra,
    )
    return audit_native_elf(
        header=header,
        dynamic=dynamic,
        program_headers=program,
        dynamic_symbols=symbols,
        filename="frostwork_native_probe.cpython-314-aarch64-linux-android.so",
        expected_libpython="libpython3.14.so",
        declared_android_api=29,
    )


def test_audits_android_arm64_elf_and_reports_policy_facts():
    result = _audit()
    assert result["status"] == "passed"
    assert result["machine"] == "AArch64"
    assert result["soname"].endswith(".so")
    assert result["needed"] == ["libpython3.14.so", "libc.so"]
    assert result["minimum_load_alignment"] == 16384
    assert result["undefined_dynamic_symbol_count"] == 2
    assert result["android_api_validation"] == "compiler-target-declaration; not inferred from ELF"


@pytest.mark.parametrize(
    ("dynamic_extra", "message"),
    [
        (" 0x000000000000000f (RPATH) Library rpath: [/tmp/build/lib]\n", "DT_RPATH"),
        (" 0x000000000000001d (RUNPATH) Library runpath: [/tmp/build/lib]\n", "DT_RUNPATH"),
        (" 0x0000000000000016 (TEXTREL) 0x0\n", "DT_TEXTREL"),
        (" 0x0000000000000001 (NEEDED) Shared library: [/tmp/libpython3.14.so]\n", "SONAMEs"),
    ],
)
def test_rejects_unsafe_dynamic_entries(dynamic_extra, message):
    with pytest.raises(ElfAuditError, match=message):
        _audit(dynamic_extra=dynamic_extra)


def test_allows_relocatable_origin_runpath():
    result = _audit(
        dynamic_extra=" 0x000000000000001d (RUNPATH) Library runpath: [$ORIGIN/lib]\n"
    )
    assert result["runpath"] == ["$ORIGIN/lib"]


def test_rejects_writable_executable_load_segment():
    with pytest.raises(ElfAuditError, match="writable and executable"):
        _audit(
            program_extra="  LOAD 0x003000 0x000000000000c000 0x000000000000c000 0x001000 0x001000 RWE 0x4000\n"
        )


def test_rejects_insufficient_load_alignment():
    with pytest.raises(ElfAuditError, match="alignment"):
        _audit(
            program_extra="  LOAD 0x003000 0x000000000000c000 0x000000000000c000 0x001000 0x001000 RW 0x1000\n"
        )


def test_rejects_missing_section_headers():
    with pytest.raises(ElfAuditError, match="section headers"):
        _audit(header_extra="Number of section headers: 0\n")


def test_rejects_wrong_android_api_declaration():
    header, dynamic, program, symbols = _fixtures()
    with pytest.raises(ElfAuditError, match="below Frostwork"):
        audit_native_elf(
            header=header,
            dynamic=dynamic,
            program_headers=program,
            dynamic_symbols=symbols,
            filename="frostwork_native_probe.cpython-314-aarch64-linux-android.so",
            expected_libpython="libpython3.14.so",
            declared_android_api=24,
        )
