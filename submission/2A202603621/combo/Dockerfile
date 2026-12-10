# Image cho cột "srt + container": srt (bubblewrap) chạy BÊN TRONG container có giới hạn tài nguyên.
FROM node:22-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends python3 bubblewrap socat ripgrep curl ca-certificates >/dev/null \
 && npm install -g @anthropic-ai/sandbox-runtime@0.0.83 >/dev/null 2>&1 && rm -rf /var/lib/apt/lists/*
