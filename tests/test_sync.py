import hashlib, json, pathlib, sys, tempfile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "scripts"))
import sync

t = pathlib.Path(tempfile.mkdtemp())
def sha(b): return hashlib.sha256(b).hexdigest()
(t / "a.jhp").write_bytes(b"A1"); (t / "b.jhp").write_bytes(b"B1")
idx = {"packages": [
    {"id": "a", "version": "1.2.0", "file": "a.jhp", "sha256": sha(b"A1")},
    {"id": "b", "version": "1.0.0", "file": "b.jhp", "sha256": "0" * 64},          # 해시 불일치
    {"id": "c", "version": "1.0.0", "file": "../c.jhp"},                           # 경로 이탈
    {"id": "d", "version": "1.0.0", "file": "d.jhp", "sha256": sha(b"x")},         # 파일 없음
]}
ok, warn = sync.collect(idx, t, "o/r")
assert [e["id"] for e in ok] == ["a"] and len(warn) == 3, (ok, warn)
m = sync.merge([dict(ok[0]), dict(ok[0], version="1.10.0"), dict(ok[0], version="1.9.0")])
assert len(m) == 1 and m[0]["version"] == "1.10.0"
print("sync ok")
