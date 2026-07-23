FROM python:3.12-slim

# working directory inside the container
WORKDIR /app

# install requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# rest of code into the container
COPY . .

# what to do when the container starts
CMD ["python", "data-ingester.py"]