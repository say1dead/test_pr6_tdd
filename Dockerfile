FROM python:3.14-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src ./src
RUN python -m pip install --no-cache-dir .
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "meeting_rooms.api.app:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
