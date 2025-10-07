# syntax=docker/dockerfile:1

# Stage 1: Build dependencies
FROM python:3.9-slim-bullseye AS builder

RUN mkdir /api_development

WORKDIR /api_development

ENV PYTHONPATH=/api_development
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Install build dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    libpq-dev \
    gcc \
    pkg-config \
    libcairo2-dev \
    python3-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies
COPY requirements.txt /api_development/
COPY requirements-dev.txt /api_development/
RUN pip install --upgrade pip && \
    pip install --prefix=/install -r requirements-dev.txt

# Stage 2: Final image
FROM python:3.9-slim-bullseye

# Install runtime dependencies first
RUN apt-get update && apt-get install -y \
    netcat \
    libpq5 \
    libcairo2 \
    tree \
    && rm -rf /var/lib/apt/lists/*

# Copy Python dependencies from builder
COPY --from=builder /install /usr/local

# Create app directory with correct permissions
RUN mkdir -p /api_development && \
    chmod 755 /api_development

WORKDIR /api_development

# Copy application code as root user first
COPY . /api_development/

# Create all necessary __init__.py files
RUN find /api_development -type d -exec touch {}/__init__.py \; 2>/dev/null || true

# Set proper permissions for all files and directories
RUN chmod -R 755 /api_development && \
    find /api_development -type f -name "*.py" -exec chmod 644 {} \; && \
    find /api_development -type f -name "*.sh" -exec chmod 755 {} \;

# Create user AFTER setting permissions
RUN useradd -m -r appuser

# Give ownership to appuser AFTER everything is set up
RUN chown -R appuser:appuser /api_development

# Switch to non-root user
USER appuser

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/api_development

EXPOSE 8000

ENTRYPOINT ["/api_development/entrypoint.sh"]