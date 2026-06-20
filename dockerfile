# =========================================================
# PYTHON BASE IMAGE
# =========================================================

FROM python:3.11-slim


# =========================================================
# ENVIRONMENT
# =========================================================

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1


# =========================================================
# WORKING DIRECTORY
# =========================================================

WORKDIR /app


# =========================================================
# INSTALL SYSTEM DEPENDENCIES + ODBC DRIVER 18
# =========================================================

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    g++ \
    curl \
    gnupg \
    apt-transport-https \
    unixodbc \
    unixodbc-dev \
    libglib2.0-0 \
    libgl1 \
    && curl -fsSL https://packages.microsoft.com/keys/microsoft.asc \
    | gpg --dearmor -o /usr/share/keyrings/microsoft-prod.gpg \
    && curl -fsSL https://packages.microsoft.com/config/debian/12/prod.list \
    -o /etc/apt/sources.list.d/mssql-release.list \
    && apt-get update \
    && ACCEPT_EULA=Y apt-get install -y --no-install-recommends msodbcsql18 \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*


# =========================================================
# COPY AND INSTALL PYTHON DEPENDENCIES
# =========================================================

COPY requirements.txt ./

RUN python -m pip install --upgrade pip setuptools wheel \
    && python -m pip install --no-cache-dir -r requirements.txt


# =========================================================
# COPY PROJECT FILES
# =========================================================

COPY . .


# =========================================================
# CREATE REQUIRED FOLDERS
# =========================================================

RUN mkdir -p chunks indexes downloads


# =========================================================
# EXPOSE PORT
# =========================================================

EXPOSE 8000


# =========================================================
# START THE APP
# =========================================================

CMD ["python", "-m", "uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]