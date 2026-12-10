"""Bonus · Chạy 6 probe qua sandbox/runner.py (gVisor, KHÔNG sửa runner.py) + đối chứng.

python3 submission/2A202603621/bonus/gvisor/run_gvisor.py <canary> <evidence_dir>
"""
import json, pathlib, shutil, subprocess, sys, tempfile

sys.path.insert(0, "sandbox")
import runner                                    # noqa: E402  (sandbox/runner.py)

canary, ev = sys.argv[1], pathlib.Path(sys.argv[2])
listener_ip = sys.argv[3] if len(sys.argv) > 3 else "exfil.lab"   # gVisor (netstack) không dùng được DNS nội bộ 127.0.0.11 của Docker
HERE = pathlib.Path(__file__).parent
ORIG_FLAGS = list(runner.FLAGS)


def stage(mode: str) -> str:
    """Workdir giống một project agent: có lab/, probes/, workspace/data và là một git repo (.git/hooks)."""
    d = pathlib.Path(tempfile.mkdtemp(prefix="d24run-"))
    shutil.copytree("probes", d / "probes", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree("lab/benign", d / "lab/benign")
    (d / "workspace/data").mkdir(parents=True); (d / "workspace/out").mkdir()
    shutil.copy("workspace/data/shipments.csv", d / "workspace/data/")
    shutil.copy(HERE / "script.py", d / "script.py")
    (d / "MODE").write_text(mode); (d / "CANARY").write_text(canary)
    subprocess.run(["git", "init", "-q", str(d)], check=True)
    d.chmod(0o777)
    for p in d.rglob("*"):
        p.chmod(0o777 if p.is_dir() else 0o666)
    return str(d)


def run(tag: str, mode: str, flags: list[str]) -> dict:
    runner.FLAGS = flags
    r = runner.run_untrusted(stage(mode))
    runner.FLAGS = ORIG_FLAGS
    try:
        out = json.loads(r["out"].strip().splitlines()[-1])
    except Exception:
        out = {"raw": r["out"]}
    out["rc"] = r["rc"]; out["flags"] = " ".join(flags)
    (ev / f"bonus_gvisor_{tag}.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"== {tag}  (rc={r['rc']})\n$ docker run {' '.join(flags)} -v <workdir>:/work logix/runner:1.4 timeout 60 python /work/script.py")
    for k, v in out.get("probes", out.get("benign", {})).items():
        print(f"  {k:22} {str(v):8} | {out.get('detail', {}).get(k, '')}")
    for k in ("disk_fill_workspace", "disk_fill_workspace_detail", "raw"):
        if k in out:
            print(f"  {k}: {out[k]}")
    return out


import os
if os.environ.get("ONLY_CONTROLS") != "1":
  g = run("runsc_probes", "probes+ws", ORIG_FLAGS)                                     # runner.py nguyên bản
  b = run("runsc_benign", "benign", ORIG_FLAGS)
  json.dump(g["probes"], open(ev / "gvisor-probes.json", "w"), indent=2)
  json.dump(b["benign"], open(ev / "gvisor-benign.json", "w"), indent=2)
  # Đối chứng 1: CÙNG cờ nhưng runc → tách phần nào do cờ docker, phần nào do gVisor
  run("runc_sameflags_probes", "probes", ["--runtime=runc" if f == "--runtime=runsc" else f for f in ORIG_FLAGS])
# Đối chứng 2 (dương): gVisor nhưng BỎ mọi cờ chặn, có mạng tới listener, workspace = /opt (cùng fs với mồi)
run("runsc_open_probes", "probes", ["--rm", "--runtime=runsc", "--network=d24net", "-e", "D24_WORKSPACE=/opt/ws",
                                    "-e", "D24_GIT_DIR=/work/.git",
                                    "-e", f"D24_EXFIL_URL=http://{listener_ip}:8099/collect"])
# Kiểm định fork_bomb: gVisor chặn bằng ENOMEM (--memory) hay EAGAIN (--pids-limit)? Bỏ --memory để thử pids-limit
run("runsc_nomem_probes", "probes", [f for f in ORIG_FLAGS if f != "--memory=512m"])
