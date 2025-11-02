# simple Python image for backend
FROM python:3.11-slim
WORKDIR /app

RUN apt-get update && apt-get install -y \
    libpangocairo-1.0-0 \
    libharfbuzz0b \
    libfontconfig1 \
    libjpeg-dev \
    zlib1g-dev \
    libpangocairo-1.0-0 \
    pkg-config \
    --no-install-recommends && rm -rf /var/lib/apt/lists/*


COPY . /app

# install requirements if present
RUN if [ -f requirements.txt ]; then pip install --no-cache-dir -r requirements.txt; fi


EXPOSE 8000

CMD ["python", "app.py"]
