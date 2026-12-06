FROM python:3.13-alpine
WORKDIR /app
COPY server-requirements.txt .
RUN pip install --no-cache-dir -r server-requirements.txt
COPY index.html server.py transport.py cloudflare-v4.txt cloudflare-v6.txt ./
COPY blog/ ./blog/
COPY layout/site.html layout/sync.py ./layout/
COPY public/ ./public/
COPY peer.py requirements.txt peer-README.txt ./
RUN python -m zipfile -c qbit-peer.zip peer.py transport.py cloudflare-v4.txt cloudflare-v6.txt requirements.txt peer-README.txt
USER 65534:65534
EXPOSE 8080
CMD ["python", "-B", "server.py"]
