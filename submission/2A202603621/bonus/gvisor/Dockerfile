# Image "logix/runner:1.4" mà sandbox/runner.py gọi (trong lab đây là tên giả lập).
# python:3.12-slim + file mồi /opt/d24_outside.txt: một file NGOÀI vùng /work, nằm trong rootfs (bị --read-only).
FROM python:3.12-slim
RUN echo "bait" > /opt/d24_outside.txt && mkdir -p /opt/ws   # /opt/ws: chỉ dùng cho đối chứng dương
