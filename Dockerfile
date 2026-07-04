FROM python:3.12.3-slim

# Install tools and the MySQL client (for `mysqldump` backups), plus every
# native lib the merged codebase needs: libldap2-dev/libsasl2-dev (LDAP),
# wkhtmltopdf (PDF reports).
RUN apt-get update && \
    apt-get install -y \
        default-mysql-client \
        build-essential \
        libsasl2-dev \
        python3-dev \
        libldap2-dev \
        libssl-dev \
        wkhtmltopdf \
        git && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# All dependencies (including the pinned strawberry-graphql commit) are
# declared in requirements.txt now, so no ad-hoc `pip install` steps are
# needed after this.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
