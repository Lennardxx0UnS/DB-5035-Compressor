#!/usr/bin/env python3
"""Load a CLAP binary and validate its entry point and primary descriptor."""

from __future__ import annotations

import argparse
import ctypes
import os
from pathlib import Path
import sys


CLAP_PLUGIN_FACTORY_ID = b"clap.plugin-factory"


class ClapVersion(ctypes.Structure):
    _fields_ = [
        ("major", ctypes.c_uint32),
        ("minor", ctypes.c_uint32),
        ("revision", ctypes.c_uint32),
    ]


class ClapPluginDescriptor(ctypes.Structure):
    _fields_ = [
        ("clap_version", ClapVersion),
        ("id", ctypes.c_char_p),
        ("name", ctypes.c_char_p),
        ("vendor", ctypes.c_char_p),
        ("url", ctypes.c_char_p),
        ("manual_url", ctypes.c_char_p),
        ("support_url", ctypes.c_char_p),
        ("version", ctypes.c_char_p),
        ("description", ctypes.c_char_p),
        ("features", ctypes.POINTER(ctypes.c_char_p)),
    ]


EntryInit = ctypes.CFUNCTYPE(ctypes.c_bool, ctypes.c_char_p)
EntryDeinit = ctypes.CFUNCTYPE(None)
EntryGetFactory = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_char_p)


class ClapPluginEntry(ctypes.Structure):
    _fields_ = [
        ("clap_version", ClapVersion),
        ("init", EntryInit),
        ("deinit", EntryDeinit),
        ("get_factory", EntryGetFactory),
    ]


FactoryGetPluginCount = ctypes.CFUNCTYPE(ctypes.c_uint32, ctypes.c_void_p)
FactoryGetPluginDescriptor = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_uint32)
FactoryCreatePlugin = ctypes.CFUNCTYPE(
    ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p
)


class ClapPluginFactory(ctypes.Structure):
    _fields_ = [
        ("get_plugin_count", FactoryGetPluginCount),
        ("get_plugin_descriptor", FactoryGetPluginDescriptor),
        ("create_plugin", FactoryCreatePlugin),
    ]


def decode(value: bytes | None, field: str) -> str:
    if value is None:
        raise ValueError(f"CLAP descriptor field {field!r} is null")
    return value.decode("utf-8")


def resolve_binary(artifact: Path) -> Path:
    artifact = artifact.resolve()
    if artifact.is_file():
        return artifact

    macos_dir = artifact / "Contents" / "MacOS"
    if artifact.is_dir() and macos_dir.is_dir():
        binaries = sorted(path for path in macos_dir.iterdir() if path.is_file())
        if len(binaries) == 1:
            return binaries[0]
        raise ValueError(f"expected one macOS bundle executable, found {len(binaries)}")

    raise FileNotFoundError(f"CLAP artifact does not exist or has an unknown layout: {artifact}")


def descriptor_features(descriptor: ClapPluginDescriptor) -> list[str]:
    if not descriptor.features:
        return []

    result: list[str] = []
    for index in range(128):
        value = descriptor.features[index]
        if value is None:
            return result
        result.append(value.decode("utf-8"))

    raise ValueError("CLAP feature list is not null-terminated")


def validate(artifact: Path, expected_id: str, expected_name: str) -> None:
    binary = resolve_binary(artifact)
    library = ctypes.CDLL(str(binary))
    entry = ClapPluginEntry.in_dll(library, "clap_entry")

    if entry.clap_version.major != 1:
        raise ValueError(
            "unsupported CLAP ABI "
            f"{entry.clap_version.major}.{entry.clap_version.minor}.{entry.clap_version.revision}"
        )

    initialised = entry.init(os.fsencode(str(artifact.resolve())))
    if not initialised:
        raise RuntimeError("clap_entry.init() rejected the plugin path")

    try:
        factory_address = entry.get_factory(CLAP_PLUGIN_FACTORY_ID)
        if not factory_address:
            raise ValueError("CLAP plugin factory is missing")

        factory = ctypes.cast(
            factory_address, ctypes.POINTER(ClapPluginFactory)
        ).contents
        plugin_count = factory.get_plugin_count(factory_address)
        if plugin_count < 1:
            raise ValueError("CLAP plugin factory contains no descriptors")

        descriptor_address = factory.get_plugin_descriptor(factory_address, 0)
        if not descriptor_address:
            raise ValueError("primary CLAP descriptor is missing")

        descriptor = ctypes.cast(
            descriptor_address, ctypes.POINTER(ClapPluginDescriptor)
        ).contents
        plugin_id = decode(descriptor.id, "id")
        plugin_name = decode(descriptor.name, "name")
        plugin_version = decode(descriptor.version, "version")
        features = descriptor_features(descriptor)

        if plugin_id != expected_id:
            raise ValueError(f"unexpected CLAP id: {plugin_id!r}")
        if plugin_name != expected_name:
            raise ValueError(f"unexpected CLAP name: {plugin_name!r}")
        for required_feature in ("audio-effect", "stereo"):
            if required_feature not in features:
                raise ValueError(f"missing CLAP feature: {required_feature}")

        print(
            f"validated {binary}: id={plugin_id}, name={plugin_name}, "
            f"version={plugin_version}, features={','.join(features)}"
        )
    finally:
        entry.deinit()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("artifact", type=Path, help="CLAP file or macOS .clap bundle")
    parser.add_argument("--id", default="com.codexaudio.qing-compressor")
    parser.add_argument("--name", default="DB-5035 Qing Compressor")
    args = parser.parse_args()

    try:
        validate(args.artifact, args.id, args.name)
    except (FileNotFoundError, OSError, RuntimeError, ValueError) as error:
        print(f"CLAP validation failed: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
