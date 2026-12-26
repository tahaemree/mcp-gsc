FROM python:3.13-slim@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f
WORKDIR /app
COPY requirements.txt ./
RUN python -m pip install --no-cache-dir --require-hashes --only-binary=:all: -r requirements.txt
COPY gsc_server.py gsc_auth.py gsc_page.py gsc_verify.py gsc_opportunities.py gsc_experiments.py ./
USER 65532:65532
CMD ["python", "-B", "gsc_server.py"]
