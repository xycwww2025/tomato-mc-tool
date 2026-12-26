#!/usr/bin/env python3
"""Extract reproducible static metadata from a Windows PE file.

This script does not execute the target. It only reads the file, parses PE
metadata, and extracts printable ASCII/UTF-16 strings.
"""

from __future__ import annotations

import hashlib
import json
import re
import sys
from collections import OrderedDict
from pathlib import Path

import pefile


ASCII_RE = re.compile(rb"[\x20-\x7e]{5,}")
UTF16_RE = re.compile(rb"(?:[\x20-\x7e]\x00){5,}")
URL_RE = re.compile(r"https?://[^\s\"'<>\\)]+", re.I)
CLI_RE = re.compile(r"(?<![A-Za-z0-9])--[A-Za-z0-9][A-Za-z0-9_-]*(?:=[^\s\"'<>]*)?")
MC_RE = re.compile(r"minecraft:[A-Za-z0-9_./:-]+")
RS_RE = re.compile(r"[^\s\"'<>|]*\.rs(?:[\\/][^\s\"'<>|]*)*", re.I)
CARGO_REG_RE = re.compile(r"(?:^|[\\/])cargo[\\/]registry[\\/]([^\\/]+)[\\/]([^\\/]+)", re.I)
SECRET_PATTERNS = {
    "github_token": re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}"),
    "aws_access_key": re.compile(r"AKIA[0-9A-Z]{16}"),
    "jwt": re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    "private_key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "password_assignment": re.compile(r"(?i)(?:password|passwd|secret|token)\s*[=:]\s*['\"][^'\"]{6,}['\"]"),
}


def read_strings(data: bytes) -> list[str]:
    values: list[str] = []
    seen: set[str] = set()

    for match in ASCII_RE.finditer(data):
        value = match.group(0).decode("ascii", errors="replace").strip()
        if value and value not in seen:
            seen.add(value)
            values.append(value)

    for match in UTF16_RE.finditer(data):
        value = match.group(0).decode("utf-16le", errors="replace").strip()
        if value and value not in seen:
            seen.add(value)
            values.append(value)

    return values


def normalize_path(value: str) -> str:
    return value.replace("\\", "/")


def classify_rs_paths(strings: list[str]) -> dict[str, list[str]]:
    groups = {"app": [], "cargo_registry": [], "rust_std": [], "other": []}
    seen = {key: set() for key in groups}

    for raw in strings:
        for path in RS_RE.findall(raw):
            path = path.strip("\"'()[]{}")
            if not path.endswith(".rs"):
                continue
            normalized = normalize_path(path)
            lower = normalized.lower()

            if "/cargo/registry/" in lower:
                bucket = "cargo_registry"
            elif "/rustc/" in lower or "/library/" in lower:
                bucket = "rust_std"
            elif "/src/" in lower or lower.endswith("/main.rs") or lower.endswith("/lib.rs"):
                bucket = "app"
            else:
                bucket = "other"

            if normalized not in seen[bucket]:
                seen[bucket].add(normalized)
                groups[bucket].append(normalized)

    for key in groups:
        groups[key].sort()
    return groups


def extract_crates(paths: list[str]) -> list[dict[str, str]]:
    crates: dict[str, dict[str, str]] = OrderedDict()
    for path in paths:
        match = CARGO_REG_RE.search(normalize_path(path))
        if not match:
            continue
        registry_hash, crate_dir = match.groups()
        crate_name, _, version = crate_dir.partition("-")
        key = f"{crate_name}-{version}"
        crates[key] = {
            "registry_hash": registry_hash,
            "crate": crate_name,
            "version": version,
            "example_path": path,
        }
    return list(crates.values())


def unique_matches(strings: list[str], regex: re.Pattern[str], limit: int | None = None) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for value in strings:
        for match in regex.findall(value):
            if match not in seen:
                seen.add(match)
                result.append(match)
                if limit is not None and len(result) >= limit:
                    return result
    return result


def extract_tomato_functions(strings: list[str]) -> list[str]:
    """Extract visible snake_case function names from legacy Rust symbols.

    The binary retains Rust legacy-mangled symbols. This is a heuristic
    token scan, not a full demangler, so it should be treated as an index.
    """
    marker = "13tomato_native"
    token_re = re.compile(r"(?<![A-Za-z0-9])(\d+)([a-z_][a-z0-9_]{2,})")
    ignored_prefixes = ("rust", "core", "alloc", "std", "hashbrown", "gimli", "addr2line")
    names: set[str] = set()

    for value in strings:
        if not value.startswith("_R") or marker not in value:
            continue
        tail = value.split(marker, 1)[1]
        for _length, token in token_re.findall(tail):
            if token in {"tomato", "native", "llvm"} or token.startswith(ignored_prefixes):
                continue
            # The first lowercase identifier after the crate path is usually
            # the target function or impl method. Generic arguments follow it.
            names.add(token.rstrip("_0123456789"))
            break
    return sorted(names)


def extract_debug(pe: pefile.PE) -> list[dict[str, object]]:
    entries: list[dict[str, object]] = []
    for directory in getattr(pe, "DIRECTORY_ENTRY_DEBUG", []) or []:
        entry = {
            "type": getattr(directory.struct, "Type", None),
            "type_name": getattr(directory, "entry_type", None),
        }
        codeview = getattr(directory, "entry", None)
        if codeview is not None:
            pdb = getattr(codeview, "PdbFileName", None)
            if isinstance(pdb, bytes):
                pdb = pdb.split(b"\x00", 1)[0].decode("utf-8", errors="replace")
            entry["pdb_file_name"] = pdb
            entry["signature"] = getattr(codeview, "Signature", None)
            entry["age"] = getattr(codeview, "Age", None)
        entries.append(entry)
    return entries


def extract_imports(pe: pefile.PE) -> list[dict[str, list[str]]]:
    result: list[dict[str, list[str]]] = []
    for entry in getattr(pe, "DIRECTORY_ENTRY_IMPORT", []) or []:
        names: list[str] = []
        for imp in entry.imports:
            if imp.name:
                names.append(imp.name.decode("ascii", errors="replace"))
        result.append({"dll": entry.dll.decode("ascii", errors="replace"), "functions": names})
    return result


def main(exe_path: Path, output_dir: Path) -> int:
    data = exe_path.read_bytes()
    pe = pefile.PE(str(exe_path), fast_load=False)
    strings = read_strings(data)

    rs_groups = classify_rs_paths(strings)
    all_rs = [p for values in rs_groups.values() for p in values]
    cargo_crates = extract_crates(all_rs)
    urls = unique_matches(strings, URL_RE, limit=200)
    cli_flags = unique_matches(strings, CLI_RE, limit=300)
    mc_ids = unique_matches(strings, MC_RE, limit=500)
    tomato_functions = extract_tomato_functions(strings)

    secret_hits: dict[str, int] = {}
    for name, pattern in SECRET_PATTERNS.items():
        count = 0
        for value in strings:
            if pattern.search(value):
                count += 1
        if count:
            secret_hits[name] = count

    sections = []
    for section in pe.sections:
        name = section.Name.rstrip(b"\x00").decode("ascii", errors="replace")
        sections.append({
            "name": name,
            "virtual_address": hex(section.VirtualAddress),
            "virtual_size": section.Misc_VirtualSize,
            "raw_size": section.SizeOfRawData,
            "entropy": round(section.get_entropy(), 4),
        })

    summary = {
        "file": {
            "name": exe_path.name,
            "size_bytes": len(data),
            "sha256": hashlib.sha256(data).hexdigest(),
            "md5": hashlib.md5(data).hexdigest(),
        },
        "pe": {
            "machine": hex(pe.FILE_HEADER.Machine),
            "number_of_sections": pe.FILE_HEADER.NumberOfSections,
            "timestamp": pe.FILE_HEADER.TimeDateStamp,
            "subsystem": getattr(pe.OPTIONAL_HEADER, "Subsystem", None),
            "image_base": hex(pe.OPTIONAL_HEADER.ImageBase),
            "entry_point": hex(pe.OPTIONAL_HEADER.AddressOfEntryPoint),
            "sections": sections,
        },
        "debug": extract_debug(pe),
        "imports": extract_imports(pe),
        "strings": {
            "count": len(strings),
            "source_paths": rs_groups,
            "cargo_crates": cargo_crates,
            "urls": urls,
            "cli_flags": cli_flags,
            "minecraft_identifiers": mc_ids,
            "tomato_functions": tomato_functions,
            "possible_secret_pattern_counts": secret_hits,
        },
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "extraction-summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    (output_dir / "all-strings.txt").write_text("\n".join(strings), encoding="utf-8")

    lines = [
        "# Extracted candidate strings",
        "",
        "## App/Rust source paths",
        *[f"- {p}" for p in rs_groups["app"]],
        "",
        "## Cargo crates",
        *[f"- {c['crate']} {c['version']}" for c in cargo_crates],
        "",
        "## URLs",
        *[f"- {u}" for u in urls],
        "",
        "## CLI-like flags",
        *[f"- {f}" for f in cli_flags],
        "",
        "## Tomato-native function-name candidates",
        *[f"- {f}" for f in tomato_functions],
        "",
        "## Minecraft identifiers",
        *[f"- {m}" for m in mc_ids],
        "",
    ]
    (output_dir / "candidates.md").write_text("\n".join(lines), encoding="utf-8")

    print(json.dumps({
        "output_dir": str(output_dir),
        "strings": len(strings),
        "app_source_paths": len(rs_groups["app"]),
        "cargo_crates": len(cargo_crates),
        "urls": len(urls),
        "cli_flags": len(cli_flags),
        "minecraft_ids": len(mc_ids),
        "secret_patterns": secret_hits,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: extract_pe_info.py <exe> <output-dir>")
    raise SystemExit(main(Path(sys.argv[1]), Path(sys.argv[2])))
