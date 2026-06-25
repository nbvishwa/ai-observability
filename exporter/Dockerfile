FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY cursor_exporter.py .
EXPOSE 9187
CMD ["python", "cursor_exporter.py"]
