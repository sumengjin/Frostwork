"""Static ELF policy checks for Android ARM64 native extensions.

Android API compatibility is a build declaration: the target API is supplied to
Clang/LLD. It cannot be reliably inferred from an ELF file alone.
"""
from __future__ import annotations

import re


class ElfAuditError(ValueError):
    """Raised when a native library violates Frostwork's Android ELF policy."""


def _dynamic_values(output: str, tag: str) -> list[str]:
    pattern = re.compile(
        rf"\\({re.escape(tag)}\\).*?(?:Shared library|Library soname|Library rpath|Library runpath): \\[([^]]*)\\]"
    )
    return pattern.findall(output)


def _load_segments(output: str) -> list[tuple[str, int]]:
    segments: list[tuple[str, int]] = []
    for line in output.splitlines():
        fields = line.split()
        if not fields or fields[0] != "LOAD":
            continue
        if len(fields) < 2:
            raise ElfAuditError("malformed PT_LOAD program header")
        flags_index = next(
            (index for index, field in enumerate(fields) if field in {"R", "RW", "RE", "RWE", "RX", "RWX"}),
            None,
        )
        if flags_index is None or flags_index + 1 >= len(fields):
            raise ElfAuditError("cannot parse PT_LOAD flags/alignment")
        try:
            alignment = int(fields[flags_index + 1], 0)
        except ValueError as exc:
            raise ElfAuditError("invalid PT_LOAD alignment") from exc
        segments.append((fields[flags_index], alignment))
    return segments


def _undefined_symbols(output: str) -> list[str]:
    undefined: list[str] = []
    for line in output.splitlines():
        if " UND " not in f" {line} ":
            continue
        fields = line.split()
        if fields:
            name = fields[-1]
            if name not in {"0", ""}:
                undefined.append(name)
    return sorted(set(undefined))


def audit_native_elf(*, header: str, dynamic: str, program_headers: str,
                     dynamic_symbols: str, filename: str,
                     expected_libpython: str, declared_android_api: int,
                     minimum_load_alignment: int = 16384) -> dict[str, object]:
    if "Class: ELF64" not in header:
        raise ElfAuditError("native extension must be ELF64")
    if "Data: 2's complement, little endian" not in header:
        raise ElfAuditError("native extension must be little-endian")
    if not re.search(r"Type:\s+DYN\\b", header):
        raise ElfAuditError("native extension must be an ELF shared object (ET_DYN)")
    if not re.search(r"Machine:\s+AArch64\\b", header):
        raise ElfAuditError("native extension is not ELF AArch64")
    section_count = re.search(r"Number of section headers:\s*(\\d+)", header)
    if not section_count or int(section_count.group(1)) <= 0:
        raise ElfAuditError("Android native libraries must retain ELF section headers")
    if declared_android_api < 29:
        raise ElfAuditError("declared Android API is below Frostwork's API 29 baseline")

    sonames = _dynamic_values(dynamic, "SONAME")
    if sonames != [filename]:
        raise ElfAuditError(f"ELF SONAME must exactly match its filename: {filename}")
    needed = _dynamic_values(dynamic, "NEEDED")
    if expected_libpython not in needed:
        raise ElfAuditError(f"DT_NEEDED must include {expected_libpython}")
    if any("/" in name or "\\\\" in name or re.match(r"^[A-Za-z]:", name) for name in needed):
        raise ElfAuditError("DT_NEEDED entries must be library SONAMEs, not build-host paths")

    if re.search(r"\\(TEXTREL\\)", dynamic):
        raise ElfAuditError("DT_TEXTREL is forbidden for Android native extensions")
    if _dynamic_values(dynamic, "RPATH"):
        raise ElfAuditError("DT_RPATH is forbidden; use a relocatable DT_RUNPATH only when required")
    runpaths = _dynamic_values(dynamic, "RUNPATH")
    for runpath in runpaths:
        for entry in runpath.split(":"):
            if entry and not (entry == "$ORIGIN" or entry.startswith("$ORIGIN/")):
                raise ElfAuditError(f"DT_RUNPATH must be relocatable via $ORIGIN: {entry}")

    segments = _load_segments(program_headers)
    if not segments:
        raise ElfAuditError("ELF file has no PT_LOAD segments")
    if any("W" in flags and "E" in flags for flags, _ in segments):
        raise ElfAuditError("writable and executable PT_LOAD segments are forbidden")
    if any(alignment < minimum_load_alignment for _, alignment in segments):
        raise ElfAuditError(
            f"PT_LOAD alignment must be at least {minimum_load_alignment} bytes"
        )

    undefined = _undefined_symbols(dynamic_symbols)
    if not dynamic_symbols.strip():
        raise ElfAuditError("dynamic symbol table inspection returned no output")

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
        "load_segments": len(segments),
        "minimum_load_alignment": min(alignment for _, alignment in segments),
        "writable_executable_segments": 0,
        "undefined_dynamic_symbols": undefined,
        "undefined_dynamic_symbol_count": len(undefined),
        "declared_android_api": declared_android_api,
        "android_api_validation": "compiler-target-declaration; not inferred from ELF",
        "section_headers_present": True,
    }
