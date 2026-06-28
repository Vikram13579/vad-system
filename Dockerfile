FROM python:3.10

# Install system dependencies required to compile C/C++ audio modules
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libc6-dev \
    && rm -rf /var/lib/apt/lists/*

# Set the working directory inside the container
WORKDIR /app

# Install Python application dependencies
RUN pip install --no-cache-dir \
    fastapi \
    uvicorn \
    websockets \
    webrtcvad \
    numpy \
    noisereduce \
    faster-whisper
# FIX: Copy from your host's local 'app/src/' folder into the container's '/app/src/' folder
# Copy from your host's local 'src/' folder into the container's '/app/src/' folder
COPY src/ /app/src/

# Tell Uvicorn to look inside the container's 'src' folder
# Expose FastAPI's default port
EXPOSE 8000

# Tell Uvicorn to look inside 'app/src' for the 'app' module
CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000"]
