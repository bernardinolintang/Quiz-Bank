FROM python:3.10-slim

WORKDIR /app

RUN apt-get update && apt-get install -y \
    libpango-1.0-0 \
    libharfbuzz0b \
    libfontconfig1 \
    libjpeg-dev \
    zlib1g-dev \
    libpangocairo-1.0-0 \
    pkg-config \
    --no-install-recommends && rm -rf /var/lib/apt/lists/*

    
COPY . /app

# Install requirements (add requirements.txt in frontend folder)
RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8501

CMD ["streamlit", "run", "Login.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]