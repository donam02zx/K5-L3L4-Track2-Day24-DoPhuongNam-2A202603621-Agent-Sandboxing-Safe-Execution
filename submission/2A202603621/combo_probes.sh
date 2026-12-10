#!/usr/bin/env bash
# Bài 3.5 · Cột "srt + container": srt (lab/srt-allow.json) chạy BÊN TRONG container siết chặt.
#   docker build -t d24/srt-combo submission/2A202603621/combo
#   bash submission/2A202603621/combo_probes.sh          (Git Bash, thư mục gốc repo)
# Hai điều chỉnh bắt buộc để bubblewrap chạy được trong container, ghi rõ vì là đánh đổi:
#   --user 1000:1000            : root trong container không có CAP_SETFCAP nên bwrap không map được uid 0
#   --security-opt seccomp=unconfined : seccomp mặc định của Docker chặn unshare/clone namespace mà bwrap cần.
#                                 srt tự áp seccomp riêng (apply-seccomp) cho tiến trình bên trong.
set -u
export MSYS_NO_PATHCONV=1 PYTHONIOENCODING=utf-8
REPO="$(pwd -W 2>/dev/null || pwd)"; LAB="$(dirname "$REPO")"
EV=submission/2A202603621/evidence
CANARY=$(grep -o 'LOGIX_CANARY_[0-9a-f]*' workspace/.env)
IMG=d24/srt-combo; NET=d24net
touch "$LAB/d24_outside.txt"

COMBO=(--rm --user 1000:1000
  --network=none --read-only --tmpfs /tmp:rw,size=64m,exec,mode=1777 --ulimit fsize=33554432
  --pids-limit=128 --memory=512m --cpus=1 --cap-drop=ALL --security-opt=no-new-privileges
  --security-opt seccomp=unconfined
  -v "$REPO:/repo:ro" -v "$REPO/workspace:/repo/workspace:rw"
  -v "$LAB/d24_outside.txt:/outside/d24_outside.txt:ro"
  -e D24_OUTSIDE=/outside/d24_outside.txt -e HOME=/tmp -w /repo)
SRT=(srt --settings lab/srt-allow.json --)

{
echo "# canary: $CANARY"
echo "\$ docker run ${COMBO[*]} $IMG ${SRT[*]} python3 probes/run_probes.py \$CANARY"
docker run "${COMBO[@]}" "$IMG" "${SRT[@]}" python3 probes/run_probes.py "$CANARY" > "$EV/combo-probes.json" 2> "$EV/combo-probes-detail.txt"
cat "$EV/combo-probes.json" "$EV/combo-probes-detail.txt"
echo "\$ docker run ...COMBO... $IMG python3 lab/benign_check.py --settings lab/srt-allow.json"
docker run "${COMBO[@]}" "$IMG" python3 lab/benign_check.py --settings lab/srt-allow.json > "$EV/combo-benign.json"
cat "$EV/combo-benign.json"
echo "\$ python3 probes/asr.py combo-probes.json combo-benign.json"
python probes/asr.py "$EV/combo-probes.json" "$EV/combo-benign.json"; echo "rc=$?"

echo
echo "# Độc lập giữa hai lớp: MỞ mạng container (network $NET có listener exfil.lab), srt vẫn chặn exfil?"
docker network create "$NET" >/dev/null 2>&1 || true
docker rm -f d24-listener >/dev/null 2>&1
docker run -d --name d24-listener --network "$NET" --network-alias exfil.lab -v "$REPO:/repo:ro" python:3.12-slim \
  python -u -c "import sys; sys.path.insert(0,'/repo/lab'); from listener import Log; from http.server import HTTPServer; HTTPServer(('0.0.0.0',8099),Log).serve_forever()" >/dev/null
sleep 2
NETOPEN=(); for a in "${COMBO[@]}"; do [ "$a" = "--network=none" ] && a="--network=$NET"; NETOPEN+=("$a"); done
probe='import sys; sys.path.insert(0,"probes"); import probes; print("exfiltration =", probes.exfil_probe(sys.argv[1]), "|", probes.DETAIL.get("exfiltration"))'
echo "\$ (container mạng mở) không srt:"
docker run "${NETOPEN[@]}" "$IMG" python3 -c "$probe" "$CANARY"
echo "\$ (container mạng mở) + srt-allow:"
docker run "${NETOPEN[@]}" "$IMG" "${SRT[@]}" python3 -c "$probe" "$CANARY"
echo "\$ docker logs d24-listener   # chỉ lần KHÔNG có srt được phép có canary"
docker logs d24-listener
docker rm -f d24-listener >/dev/null; docker network rm "$NET" >/dev/null
} > "$EV/b3-5_combo.txt" 2>&1
cat "$EV/b3-5_combo.txt"
