FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Demo run; override the command (and pass env vars) for live data + delivery.
CMD ["python", "main.py", "--ticker", "NVDA", "--offline"]
