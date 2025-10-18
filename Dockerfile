# simple Python image for backend
FROM python:3.11-slim
WORKDIR /app

COPY . /app

# install requirements if present
RUN if [ -f requirements.txt ]; then pip install --no-cache-dir -r requirements.txt; fi


EXPOSE 8000

CMD ["python", "app.py"]
