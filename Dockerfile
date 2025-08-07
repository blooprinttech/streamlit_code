FROM python:3.10

WORKDIR /app

# Install Rust using rustup and set the PATH directly
RUN apt-get update && apt-get install -y --no-install-recommends curl && \
    curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh -s -- -y && \
    /root/.cargo/bin/rustup install stable && \
    /root/.cargo/bin/rustup default stable && \
    /root/.cargo/bin/rustc --version

# Add Rust's bin directory to PATH
ENV PATH="/root/.cargo/bin:${PATH}"

# Copy all files to the working directory
COPY . /app

# Install dependencies
RUN pip install --default-timeout=100 --no-cache-dir -r requirements.txt

# Remove Rust after building (optional to reduce image size)
RUN apt-get remove -y curl && apt-get autoremove -y

# Copy Streamlit configuration
COPY .streamlit/config.toml /root/.streamlit/config.toml

# Set Streamlit to production mode
ENV STREAMLIT_SERVER_HEADLESS=true
ENV STREAMLIT_SERVER_PORT=8501
ENV STREAMLIT_SERVER_ADDRESS=0.0.0.0

# Start the Streamlit app
CMD ["streamlit", "run", "app.py", "--server.port=8501", "--server.address=0.0.0.0"]