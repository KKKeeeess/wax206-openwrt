#!/usr/bin/env python3
import re
import subprocess
import sys
from pathlib import Path

dts_path = Path("target/linux/mediatek/dts/mt7622-netgear-wax206.dts")
mk_path = Path("target/linux/mediatek/image/mt7622.mk")

if not dts_path.exists() or not mk_path.exists():
    sys.exit("ERROR: DTS or mt7622.mk not found!")

dts = dts_path.read_text()

# 将 partition@2c0000 (firmware) 及其后的原厂分区替换为 246MB firmware (6MB kernel + 240MB ubi)
# 0x2c0000 + 0x0f600000 = 0x0f8c0000，距离 256MB (0x10000000) 末尾保留 7.25MB 给 BMT-v2 坏块表
new_firmware_block = """\t\t\tpartition@2c0000 {
\t\t\t\tlabel = "firmware";
\t\t\t\treg = <0x2c0000 0x0f600000>;

\t\t\t\tcompatible = "fixed-partitions";
\t\t\t\t#address-cells = <1>;
\t\t\t\t#size-cells = <1>;

\t\t\t\tpartition@0 {
\t\t\t\t\tlabel = "kernel";
\t\t\t\t\treg = <0x0 0x600000>;
\t\t\t\t};

\t\t\t\tpartition@600000 {
\t\t\t\t\tlabel = "ubi";
\t\t\t\t\treg = <0x600000 0x0f000000>;
\t\t\t\t};
\t\t\t};"""

pattern = re.compile(
    r'\t\t\tpartition@2c0000\s*\{[\s\S]*?(?=\n\t\t\};)',
    re.MULTILINE,
)
new_dts, count = pattern.subn(new_firmware_block, dts, count=1)

if count != 1 or 'label = "Factory"' not in new_dts:
    sys.exit("ERROR: Failed to patch WAX206 DTS partition block safely!")

dts_path.write_text(new_dts)

# 放宽 mt7622.mk 中 netgear_wax206 的 IMAGE_SIZE 限制（改为 131072k = 128MB）
mk = mk_path.read_text()
mk_pattern = re.compile(
    r'(define Device/netgear_wax206[\s\S]*?IMAGE_SIZE\s*:=\s*)\d+k'
)
new_mk, mk_count = mk_pattern.subn(r'\g<1>131072k', mk, count=1)
if mk_count != 1:
    sys.exit("ERROR: Failed to patch IMAGE_SIZE in mt7622.mk!")

mk_path.write_text(new_mk)

print("=== DTS & MK DIFF ===")
subprocess.run(["git", "diff", str(dts_path), str(mk_path)], check=False)
