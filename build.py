#!/usr/bin/env python3
"""Build independently authored ARM64 helpers and a version-locked touch module."""
import argparse
import json
import re
from pathlib import Path
import struct
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parent
PROFILES = json.loads((ROOT / 'profiles.json').read_text())
TOOLS = ('touchctl', 'thpctl', 'halgame', 'halsuper')


def elf_text_to_executable(data):
    if data[:6] != b'\x7fELF\x02\x01' or struct.unpack_from('<H', data, 18)[0] != 183:
        raise ValueError('Expected a little-endian AArch64 ELF64 object')
    offset = struct.unpack_from('<Q', data, 40)[0]
    size, count, names_index = struct.unpack_from('<HHH', data, 58)
    sections = [struct.unpack_from('<IIQQQQIIQQ', data, offset + i * size) for i in range(count)]
    if any(s[1] in (4, 9) and s[5] for s in sections):
        raise ValueError('Unexpected relocations; refusing to generate executable')
    string_section = sections[names_index]
    names = data[string_section[4]:string_section[4] + string_section[5]]
    text = next(s for s in sections if names[s[0]:].split(b'\0')[0] == b'.text')
    code = data[text[4]:text[4] + text[5]]
    if len(code) != text[5]:
        raise ValueError('Truncated object')
    total = 4096 + len(code)
    header = struct.pack('<16sHHIQQQIHHHHHH', b'\x7fELF\x02\x01\x01' + b'\0' * 9,
                         2, 183, 1, 0x401000, 64, 0, 0, 64, 56, 1, 0, 0, 0)
    program = struct.pack('<IIQQQQQQ', 1, 5, 0, 0x400000, 0x400000, total, total, 4096)
    return (header + program).ljust(4096, b'\0') + code


def build_tools(clang='clang'):
    result = {}
    with tempfile.TemporaryDirectory() as directory:
        for name in TOOLS:
            obj = Path(directory) / (name + '.o')
            subprocess.run([clang, '-target', 'aarch64-linux-gnu', '-c', str(ROOT / 'src' / (name + '.S')), '-o', str(obj)], check=True)
            result[name] = elf_text_to_executable(obj.read_bytes())
    return result


def render(profile, mode, tools):
    module_id = 'k80_touch_game' if mode == '240' else 'k80_touch_super'
    values = {'ROM': profile['rom'], 'FOCALTECH_SHA256': profile['focaltech_sha256'],
              'XIAOMI_TOUCH_SHA256': profile['xiaomi_touch_sha256'], 'HAL_SHA256': profile['hal_sha256'],
              'MODULE_ID': module_id, 'OTHER_ID': 'k80_touch_super' if mode == '240' else 'k80_touch_game', 'MODE': mode}
    contents = dict(tools)
    for file in (ROOT / 'module').iterdir():
        if not file.is_file():
            continue
        text = file.read_text()
        for key, value in values.items():
            text = text.replace('@' + key + '@', value)
        if re.search(r'@[A-Z0-9_]+@', text):
            raise ValueError('Unresolved template token')
        contents[file.name] = text.encode()
    return contents


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile', required=True, choices=list(PROFILES))
    parser.add_argument('--mode', required=True, choices=('240', '480'))
    parser.add_argument('--clang', default='clang')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    output = args.output or Path('build') / ('K80Pro-Touch-' + args.mode + '-' + args.profile + '.zip')
    if output.exists():
        parser.error('Output already exists; choose another path')
    try:
        contents = render(PROFILES[args.profile], args.mode, build_tools(args.clang))
        output.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(output, 'x', compression=zipfile.ZIP_DEFLATED) as archive:
            for name, data in contents.items():
                info = zipfile.ZipInfo(name, date_time=(2026, 11, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = (0o100755 if name.endswith('.sh') or name in TOOLS else 0o100644) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, data)
    except (OSError, ValueError, struct.error, subprocess.CalledProcessError) as error:
        parser.exit(1, str(error) + '\n')
    print('Built local module: ' + str(output))


if __name__ == '__main__':
    main()
