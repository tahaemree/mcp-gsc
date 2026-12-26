FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements.txt
COPY gsc_server.py gsc_auth.py gsc_page.py ./
USER 65532:65532
CMD ["python", "-B", "gsc_server.py"]
