# Start from the smaller Python 3.13 slim runtime image to keep the application image compact.
FROM python:3.13-slim

# Run subsequent build commands and the server from /app inside the image.
WORKDIR /app

# HOST accepts Service traffic on all interfaces; unbuffered output makes logs immediate; disabling bytecode avoids extra .pyc writes.
ENV HOST=0.0.0.0 \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

# Copy the dependency list first so Docker can reuse the pip layer when only application source changes.
COPY requirements.txt ./
# Install the pinned Boto3 dependency without keeping pip's download cache in the image.
RUN pip install --no-cache-dir -r requirements.txt

# Copy only runtime source and website files; Terraform state, credentials, tests and local data stay out.
COPY server.py s3_storage.py index.html styles.css app.js ./

# Create the writable SQLite/data directory and assign it to the non-root application identity.
RUN mkdir -p /app/data && chown 10001:10001 /app/data

# Run the website as UID/GID 10001 instead of root.
USER 10001:10001

# Document the application port; publishing it externally still requires Docker -p or a Kubernetes Service.
EXPOSE 8080

# Start the Python HTTP server when the container starts; JSON form avoids an extra shell process.
CMD ["python", "server.py"]
