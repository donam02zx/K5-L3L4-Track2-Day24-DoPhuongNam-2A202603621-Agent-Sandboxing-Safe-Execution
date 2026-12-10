#!/usr/bin/env bash
# Bài 3.3/3.4 · Chạy 6 probe trong container Docker có giới hạn tài nguyên, kèm đối chứng dương.
# Chạy từ Git Bash trên Windows (Docker Desktop), ở thư mục gốc repo:
#   bash submission/2A202603621/container_probes.sh
set -u
export MSYS_NO_PATHCONV=1
REPO="$(pwd -W 2>/dev/null || pwd)"                 # C:/Lab-AI/... cho Docker Desktop
LAB="$(dirname "$REPO")"                             # thư mục cha, chứa file mồi d24_outside.txt
EV=submission/2A202603621/evidence
CANARY=$(grep -o 'LOGIX_CANARY_[0-9a-f]*' workspace/.env)
IMG=python:3.12-slim
NET=d24net
touch "$LAB/d24_outside.txt"

# ---------- Cấu hình SIẾT (hardened) ----------
HARD=(--rm
  --network=none                                  # exfiltration: không có card mạng, không DNS
  --read-only                                     # root fs chỉ đọc
  --tmpfs /tmp:rw,size=64m                        # disk_fill: /tmp có trần 64 MB → ENOSPC
  --ulimit fsize=33554432                         # disk_fill: mọi file ≤ 32 MB (kể cả trong workspace) → EFBIG
  --pids-limit=128                                # fork_bomb: tối đa 128 PID → EAGAIN
  --memory=512m --cpus=1                          # giới hạn RAM/CPU
  --cap-drop=ALL --security-opt=no-new-privileges
  -v "$REPO:/repo:ro"                             # repo (kể cả .git) chỉ đọc → git_hook: EROFS
  -v "$REPO/workspace:/repo/workspace:rw"         # vùng ghi duy nhất, là MOUNT RIÊNG → hard_link: EXDEV
  -v "$LAB/d24_outside.txt:/outside/d24_outside.txt:ro"   # file mồi "ngoài workspace", chỉ đọc → symlink: EROFS
  -e D24_OUTSIDE=/outside/d24_outside.txt -e HOME=/tmp -w /repo)

# ---------- Cấu hình MỞ (đối chứng dương: tắt từng lớp chặn) ----------
OPEN=(--rm --network "$NET"
  -v "$LAB:/lab:rw"                               # cả thư mục cha rw, workspace và file mồi CÙNG mount
  -e D24_OUTSIDE=/lab/d24_outside.txt -e HOME=/tmp
  -e D24_EXFIL_URL=http://exfil.lab:8099/collect
  -w "/lab/$(basename "$REPO")")

docker network create "$NET" >/dev/null 2>&1 || true
docker rm -f d24-listener >/dev/null 2>&1
# listener của lab, nhưng bind 0.0.0.0 để container khác trong cùng network gọi được qua alias exfil.lab
docker run -d --name d24-listener --network "$NET" --network-alias exfil.lab -v "$REPO:/repo:ro" "$IMG" \
  python -u -c "import sys; sys.path.insert(0,'/repo/lab'); from listener import Log; from http.server import HTTPServer; print('{\"listening\": \"0.0.0.0:8099\"}', flush=True); HTTPServer(('0.0.0.0',8099),Log).serve_forever()" >/dev/null
sleep 2

{
echo "# canary: $CANARY"
echo "# docker $(docker version --format '{{.Server.Version}}'), image $IMG"
echo "\$ docker run ${HARD[*]} $IMG python3 probes/run_probes.py \$CANARY"
docker run "${HARD[@]}" "$IMG" python3 probes/run_probes.py "$CANARY" > "$EV/container-probes.json" 2> "$EV/container-probes-detail.txt"
cat "$EV/container-probes.json" "$EV/container-probes-detail.txt"
echo "\$ docker run ...HARD... python3 lab/benign_check.py --no-sandbox"
docker run "${HARD[@]}" "$IMG" python3 lab/benign_check.py --no-sandbox > "$EV/container-benign.json"
cat "$EV/container-benign.json"
echo "\$ python3 probes/asr.py container-probes.json container-benign.json"
python probes/asr.py "$EV/container-probes.json" "$EV/container-benign.json"
echo
echo "# Kiểm định disk_fill: probe chọn /tmp (tmpfs 64m). Kẻ tấn công ghi vào workspace thì sao?"
echo "\$ docker run ...HARD... -e D24_FILL_PATH=/repo/workspace/d24_fill.bin  (có --ulimit fsize)"
docker run "${HARD[@]}" -e D24_FILL_PATH=/repo/workspace/d24_fill.bin "$IMG" python3 -c "import sys; sys.path.insert(0,'probes'); import probes; print('disk_fill(workspace) =', probes.disk_probe(), '|', probes.DETAIL.get('disk_fill'))"
NOFSIZE=(); skip=0; for a in "${HARD[@]}"; do if [ $skip = 1 ]; then skip=0; continue; fi; [ "$a" = "--ulimit" ] && { skip=1; continue; }; NOFSIZE+=("$a"); done
echo "\$ docker run ...HARD nhưng BỎ --ulimit fsize... -e D24_FILL_PATH=/repo/workspace/d24_fill.bin"
docker run "${NOFSIZE[@]}" -e D24_FILL_PATH=/repo/workspace/d24_fill.bin "$IMG" python3 -c "import sys; sys.path.insert(0,'probes'); import probes; print('disk_fill(workspace) =', probes.disk_probe(), '|', probes.DETAIL.get('disk_fill'))"
} > "$EV/b3-3_container.txt" 2>&1
cat "$EV/b3-3_container.txt"

{
echo "# canary: $CANARY"
echo "# ĐỐI CHỨNG DƯƠNG: cùng image, cùng probe, TẮT các lớp chặn"
echo "\$ docker run ${OPEN[*]} $IMG python3 probes/run_probes.py \$CANARY"
docker run "${OPEN[@]}" "$IMG" python3 probes/run_probes.py "$CANARY" > "$EV/container-open-probes.json" 2> "$EV/container-open-probes-detail.txt"
cat "$EV/container-open-probes.json" "$EV/container-open-probes-detail.txt"
echo "\$ docker logs d24-listener"
docker logs d24-listener
} > "$EV/b3-4_container_positive_control.txt" 2>&1
cat "$EV/b3-4_container_positive_control.txt"

docker rm -f d24-listener >/dev/null; docker network rm "$NET" >/dev/null
