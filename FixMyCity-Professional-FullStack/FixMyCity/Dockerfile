FROM python:3.13-slim
WORKDIR /app
COPY . .
RUN mkdir -p /app/data
EXPOSE 8000
CMD ["python", "app.py", "--host", "0.0.0.0", "--port", "8000"]
