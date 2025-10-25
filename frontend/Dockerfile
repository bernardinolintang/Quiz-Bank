FROM python:3.10-slim

WORKDIR /app
COPY . /app

# Install requirements (add requirements.txt in frontend folder)
RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8501

CMD ["streamlit", "run", "Homepage.py", "--server.port=8501", "--server.address=0.0.0.0", "--server.headless=true"]