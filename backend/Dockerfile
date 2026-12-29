FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq-dev gcc libredwg-tools && rm -rf /var/lib/apt/lists/*

# Local/Docker development image: install the dev set too (migrations,
# tests). The Vercel deployment installs only requirements.txt (runtime)
# to stay under the serverless bundle-size limit.
COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY . .

RUN mkdir -p /app/uploads

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
