"""CalculiX 입력파일(.inp)에서 절점 집합(*NSET)만 읽는다(후처리에서 구속·하중 절점을 가리기 위해)."""
from __future__ import annotations

import re


def read_nsets(path) -> dict:
    sets: dict = {}
    cur = None
    gen = False
    with open(path, encoding="utf-8", errors="replace") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("**"):
                continue
            if line.startswith("*"):
                m = re.match(r"\*NSET\b.*?NSET\s*=\s*([^,\s]+)", line, flags=re.I)
                cur = m.group(1) if m else None
                gen = "GENERATE" in line.upper()
                if cur:
                    sets.setdefault(cur, [])
                # `*NODE, NSET=NALL` 같은 줄도 집합을 만든다(번호는 첫 칸).
                elif re.match(r"\*NODE\s*(,|$)", line, flags=re.I):
                    m2 = re.search(r"NSET\s*=\s*([^,\s]+)", line, flags=re.I)
                    cur = m2.group(1) if m2 else None
                    if cur:
                        sets.setdefault(cur, [])
                        gen = "NODE"
                continue
            if cur is None:
                continue
            parts = [p.strip() for p in line.rstrip(",").split(",") if p.strip()]
            if gen == "NODE":
                sets[cur].append(int(parts[0]))
            elif gen:
                a, b, *c = map(int, parts)
                sets[cur] += list(range(a, b + 1, c[0] if c else 1))
            else:
                sets[cur] += [int(p) for p in parts if p.lstrip("-").isdigit()]
    return {k: sorted(set(v)) for k, v in sets.items()}
