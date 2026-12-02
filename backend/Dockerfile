FROM python:3.12-slim
WORKDIR /app
COPY pyproject.toml ./
RUN pip install --no-cache-dir fastapi "uvicorn[standard]" "pydantic>=2" "sqlalchemy>=2" alembic openpyxl pyyaml python-multipart
COPY . .
CMD ["sh", "-c", "alembic upgrade head && python -m app.seed.loader && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
