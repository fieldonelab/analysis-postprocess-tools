"""CalculiX .dat(`*NODE PRINT`·`*EL PRINT` 텍스트 출력) 읽기. 머리 줄 형식:
    ` forces (fx,fy,fz) for set NFIX and time  0.1000000E+01`
다음 빈 줄 뒤에 `번호 값1 값2 …` 행이 이어진다.
"""
from __future__ import annotations

import re

import numpy as np

_HEAD = re.compile(r"^\s*(?P<title>.+?)\s+for set\s+(?P<set>\S+)\s+and time\s+(?P<time>[-+0-9.EeDd]+)\s*$")


def read_dat_blocks(path) -> list:
    blocks, cur = [], None
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            m = _HEAD.match(raw)
            if m:
                cur = dict(title=m["title"], set=m["set"], time=float(m["time"].replace("D", "E")), rows=[])
                blocks.append(cur)
                continue
            if cur is None or not raw.strip():
                continue
            parts = raw.split()
            try:
                cur["rows"].append([float(p.replace("D", "E")) for p in parts])
            except ValueError:
                cur = None  # 숫자 행이 아니면 이 블록은 끝
    for b in blocks:
        b["rows"] = np.asarray(b["rows"], dtype=float).reshape(len(b["rows"]), -1) if b["rows"] else np.zeros((0, 0))
    return blocks


def total_force(block: dict) -> np.ndarray:
    """`forces` 블록의 절점별 (fx, fy, fz) 를 합한 반력 [단위는 입력 단위계]."""
    if not block["title"].startswith("forces"):
        raise ValueError(f"반력 블록이 아님: {block['title']!r}")
    return block["rows"][:, 1:4].sum(axis=0)
