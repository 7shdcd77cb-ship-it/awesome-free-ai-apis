FROM python:3.12-slim
WORKDIR /app
COPY router/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY router/ ./router/
EXPOSE 20128
CMD ["python3", "router/alstack_router.py", "--host", "0.0.0.0", "--port", "20128"]
