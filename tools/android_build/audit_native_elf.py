"""Static ELF policy checks for Android ARM64 native extensions.

Android API compatibility is a build declaration: the target API is supplied to
Clang/LLD. It cannot be reliably inferred from an ELF file alone.
"""
from __future__ import annotations

import re
import struct


class ElfAuditError(ValueError):
    """Raised when a native library violates Frostwork's Android ELF policy."""


def _elf_layout(data: bytes, minimum_load_alignment: int) -> dict[str, object]:
    if len(data) < 64 or data[:4] != b"\x7fELF":
        raise ElfAuditError("native extension is not a valid ELF file")
    if data[4] != 2:
        raise ElfAuditError("native extension must be ELF64")
    if data[5] != 1:
        raise ElfAuditError("native extension must be little-endian")
    if data[6] != 1:
        raise ElfAuditError("unsupported ELF identification version")

    e_type, e_machine = struct.unpack_from("<HH", data, 16)
    if e_type != 3:
        raise ElfAuditError("native extension must be an ELF shared object (ET_DYN)")
    if e_machine != 183:
        raise ElfAuditError("native extension is not ELF AArch64")

    e_ehsize = struct.unpack_from("<H", data, 52)[0]
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 54)
    e_shentsize, e_shnum = struct.unpack_from("<HH", data, 58)
    e_phoff = struct.unpack_from("<Q", data, 32)[0]
    e_shoff = struct.unpack_from("<Q", data, 40)[0]

    if e_ehsize != 64:
        raise ElfAuditError("invalid ELF64 header size")
    if e_shnum <= 0 or e_shoff <= 0 or e_shentsize != 64:
        raise ElfAuditError("Android native libraries must retain ELF section headers")
    if e_shoff + e_shentsize * e_shnum > len(data):
        raise ElfAuditError("ELF section header table exceeds file bounds")
    if e_phnum <= 0 or e_phoff <= 0 or e_phentsize != 56:
        raise ElfAuditError("ELF program header table is missing or malformed")
    if e_phoff + e_phentsize * e_phnum > len(data):
        raise ElfAuditError("ELF program header table exceeds file bounds")

    load_segments: list[dict[str, int]] = []
    for index in range(e_phnum):
        fields = struct.unpack_from("<IIQQQQQQ", data, e_phoff + index * e_phentsize)
        p_type, p_flags, p_offset, _, _, p_filesz, p_memsz, p_align = fields
        if p_type != 1:  # PT_LOAD
            continue
        if p_filesz > p_memsz or p_offset + p_filesz > len(data):
            raise ElfAuditError("PT_LOAD segment exceeds file bounds")
        if p_flags & 0x2 and p_flags & 0x1:
            raise ElfAuditError("writable and executable PT_LOAD segments are forbidden")
        if p_align < minimum_load_alignment:
            raise ElfAuditError(
                f"PT_LOAD alignment must be at least {minimum_load_alignment} bytes"
            )
        load_segments.append({"flags": p_flags, "alignment": p_align})

    if not load_segments:
        raise ElfAuditError("ELF file has no PT_LOAD segments")
    return {
        "load_segments": load_segments,
        "minimum_load_alignment": min(item["alignment"] for item in load_segments),
        "writable_executable_segments": 0,
    }


def _dynamic_values(output: str, tag: str) -> list[str]:
    pattern = re.compile(
        rf"\({re.escape(tag)}\).*?(?:Shared library|Library soname|Library rpath|Library runpath): \[([^\]]*)\]"
    )
    return pattern.findall(output)


def _undefined_symbols(output: str) -> list[str]:
    undefined: list[str] = []
    for line in output.splitlines():
        fields = line.split()
        if "UND" not in fields:
            continue
        name = fields[-1] if fields else ""
        if name and name not in {"0", "UND"}:
            undefined.append(name)
    return sorted(set(undefined))


def audit_native_elf(*, elf_data: bytes, dynamic: str, dynamic_symbols: str,
                     filename: str, expected_libpython: str,
                     declared_android_api: int,
                     minimum_load_alignment: int = 16384) -> dict[str, object]:
    layout = _elf_layout(elf_data, minimum_load_alignment)
    if declared_android_api < 29:
        raise ElfAuditError("declared Android API is below Frostwork's API 29 baseline")

    sonames = _dynamic_values(dynamic, "SONAME")
    if sonames != [filename]:
        raise ElfAuditError(f"ELF SONAME must exactly match its filename: {filename}")
    needed = _dynamic_values(dynamic, "NEEDED")
    if expected_libpython not in needed:
        raise ElfAuditError(f"DT_NEEDED must include {expected_libpython}")
    if any("/" in name or "\\" in name or re.match(r"^[A-Za-z]:", name) for name in needed):
        raise ElfAuditError("DT_NEEDED entries must be library SONAMEs, not build-host paths")

    if re.search(r"\(TEXTREL\)", dynamic):
        raise ElfAuditError("DT_TEXTREL is forbidden for Android native extensions")
    if _dynamic_values(dynamic, "RPATH"):
        raise ElfAuditError("DT_RPATH is forbidden; use a relocatable DT_RUNPATH only when required")
    runpaths = _dynamic_values(dynamic, "RUNPATH")
    for runpath in runpaths:
        for entry in runpath.split(":"):
            if entry and not (entry == "$ORIGIN" or entry.startswith("$ORIGIN/")):
                raise ElfAuditError(f"DT_RUNPATH must be relocatable via $ORIGIN: {entry}")

    if not dynamic_symbols.strip():
        raise ElfAuditError("dynamic symbol table inspection returned no output")
    undefined = _undefined_symbols(dynamic_symbols)

    return {
        "status": "passed",
        "elf_class": "ELF64",
        "endianness": "little",
        "machine": "AArch64",
        "type": "ET_DYN",
        "soname": sonames[0],
        "needed": needed,
        "rpath": [],
        "runpath": runpaths,
        "text_relocations": False,
        "load_segments": len(layout["load_segments"]),
        "minimum_load_alignment": layout["minimum_load_alignment"],
        "writable_executable_segments": layout["writable_executable_segments"],
        "undefined_dynamic_symbols": undefined,
        "undefined_dynamic_symbol_count": len(undefined),
        "declared_android_api": declared_android_api,
        "android_api_validation": "compiler-target-declaration; not inferred from ELF",
        "section_headers_present": True,
    }
