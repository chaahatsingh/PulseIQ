FROM python:3.13-slim

WORKDIR /app

COPY requirements.txt requirements-dev.txt ./
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY . .

# Model weights are downloaded on first start into this dir (a named volume in compose),
# so rebuilding the image doesn't re-download ~500 MB.
ENV HF_HOME=/models

EXPOSE 8001
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
