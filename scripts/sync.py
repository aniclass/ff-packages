"""패키지 저장소들의 최신 릴리스를 모아 배포 목록(index.json)을 만든다.

    python scripts/sync.py --work work --out out

각 소스 저장소의 '최신 릴리스'에서 index.json 과 .jhp 를 받아(gh), sha256 을 검증하고,
같은 id 는 더 높은 버전만 남겨 out/index.json 과 out/*.jhp 를 만든다. 이 허브는 상태를 저장하지 않는다
(매번 소스에서 다시 계산). 소스에서 빠진 패키지는 목록에서도 빠진다.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import re
import shutil
import subprocess
import sys


def ver(v: str) -> tuple[int, ...]:
    n = [int(x) for x in re.findall(r"\d+", str(v).split("-")[0])[:3]] or [0]
    return tuple(n + [0] * (3 - len(n)))


def collect(index: dict, files_dir: pathlib.Path, source: str) -> tuple[list[dict], list[str]]:
    """한 소스의 index.json 과 받은 파일들을 검증해 (유효한 항목, 경고) 로 돌려준다."""
    ok, warn = [], []
    for e in index.get("packages", []):
        pid = e.get("id", "?")
        f = e.get("file", "")
        if not f or f != pathlib.PurePosixPath(f).name or not f.endswith(".jhp"):
            warn.append(f"{source}:{pid} file 이 올바르지 않아 건너뜀 ({f!r})"); continue
        p = files_dir / f
        if not p.exists():
            warn.append(f"{source}:{pid} {f} 가 릴리스에 없어 건너뜀"); continue
        want = str(e.get("sha256", "")).lower()
        got = hashlib.sha256(p.read_bytes()).hexdigest()
        if want and want != got:
            warn.append(f"{source}:{pid} sha256 불일치로 건너뜀"); continue
        ok.append(dict(e, sha256=got, source_repo=source, size=p.stat().st_size))
    return ok, warn


def merge(entries: list[dict]) -> list[dict]:
    best: dict[str, dict] = {}
    for e in entries:
        cur = best.get(e["id"])
        if cur is None or ver(e["version"]) > ver(cur["version"]):
            best[e["id"]] = e
    return sorted(best.values(), key=lambda e: e["id"])


def gh_download(source: str, dest: pathlib.Path) -> bool:
    dest.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["gh", "release", "download", "--repo", source, "--pattern", "index.json", "--pattern", "*.jhp", "--dir", str(dest), "--clobber"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print(f"::warning::{source} 최신 릴리스를 받지 못했습니다: {r.stderr.strip()[:200]}")
        return False
    return True


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sources", default="sources.json"); ap.add_argument("--work", default="work"); ap.add_argument("--out", default="out")
    a = ap.parse_args()
    sources = json.loads(pathlib.Path(a.sources).read_text(encoding="utf-8"))["sources"]
    work, out = pathlib.Path(a.work), pathlib.Path(a.out)
    shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
    entries, failed = [], 0
    for src in sources:
        d = work / src.replace("/", "__")
        if not gh_download(src, d) or not (d / "index.json").exists():
            failed += 1; continue
        ok, warn = collect(json.loads((d / "index.json").read_text(encoding="utf-8")), d, src)
        for w in warn: print("::warning::" + w)
        entries += [dict(e, _dir=str(d)) for e in ok]
    if failed and not entries:
        print("::error::받을 수 있는 소스가 없어 중단합니다 (기존 목록을 유지)"); return 1
    final = merge(entries)
    for e in final:
        shutil.copy2(pathlib.Path(e.pop("_dir")) / e["file"], out / e["file"])
        e.pop("source_repo", None)
    (out / "index.json").write_text(json.dumps({"packages": final}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{len(final)}개 패키지: " + ", ".join(f"{e['id']} {e['version']}" for e in final))
    return 0


if __name__ == "__main__":
    sys.exit(main())
