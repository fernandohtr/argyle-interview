FROM python:3.14-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY pyproject.toml ./
COPY src/ ./src/

# Install Python dependencies
RUN pip install --no-cache-dir -e .

# Create output directory
RUN mkdir -p /output

# Set Python path
ENV PYTHONPATH=/app

CMD ["celery", "-A", "src.celery_app", "worker", "--loglevel=info", "--concurrency=4"]
