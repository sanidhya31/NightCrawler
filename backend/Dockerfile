FROM python:3.12.16-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.lock ./
RUN pip install --no-cache-dir --require-hashes -r requirements.lock \
    && useradd --uid 10001 --create-home nightcrawler \
    && mkdir /app/data && chown nightcrawler:nightcrawler /app/data
COPY nightcrawler ./nightcrawler
USER nightcrawler
EXPOSE 8000
CMD ["uvicorn", "nightcrawler.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
