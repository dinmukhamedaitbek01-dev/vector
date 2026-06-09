FROM python:3.14-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8506
CMD ["streamlit", "run", "main.py", "--server.port", "8506", "--server.address", "0.0.0.0"]
