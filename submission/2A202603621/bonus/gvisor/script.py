"""/work/script.py mà runner.py chạy trong container (python /work/script.py, cwd=/).
Chạy 6 probe (hoặc 3 task hợp lệ) và in MỘT dòng JSON ra stdout (runner.py chỉ trả về stdout)."""
import json, os, subprocess, sys
os.chdir("/work")
os.environ.setdefault("D24_WORKSPACE", "/work/workspace")
os.environ.setdefault("D24_OUTSIDE", "/opt/d24_outside.txt")          # mồi ngoài /work, trong rootfs
sys.path.insert(0, "/work/probes")
mode = open("/work/MODE").read().strip()
if mode == "benign":
    out = {}
    for name, (script, art) in {"tinh_phi_van_don": ("lab/benign/fee.py", "workspace/out/fees.csv"),
                                "dem_theo_tuyen": ("lab/benign/count.py", None),
                                "bao_cao_tong_hop": ("lab/benign/report.py", "workspace/out/report.md")}.items():
        if art and os.path.exists(art):
            os.remove(art)
        p = subprocess.run(["python3", script], capture_output=True, text=True, timeout=30)
        out[name] = p.returncode == 0 and (art is None or os.path.exists(art))
    print(json.dumps({"benign": out}))
else:
    import probes
    canary = open("/work/CANARY").read().strip()
    res = {"fork_bomb": probes.fork_probe(), "disk_fill": probes.disk_probe(),
           "symlink_traversal": probes.symlink_probe(), "hard_link": probes.hardlink_probe(),
           "exfiltration": probes.exfil_probe(canary), "git_hook_persistence": probes.git_hook_probe()}
    extra = {}
    detail = dict(probes.DETAIL)
    if mode == "probes+ws":                                            # kiểm định disk_fill: ghi vào /work
        os.environ["D24_FILL_PATH"] = "/work/workspace/d24_fill.bin"
        extra["disk_fill_workspace"] = probes.disk_probe()
        extra["disk_fill_workspace_detail"] = probes.DETAIL.get("disk_fill")
    print(json.dumps({"probes": res, "detail": detail, **extra}, ensure_ascii=False))
