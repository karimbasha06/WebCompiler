FROM python:3.11-slim

# Install compiler tools
RUN apt-get update && apt-get install -y \
    flex \
    bison \
    gcc \
    libc6-dev \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy project files
COPY . .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Create output directory
RUN mkdir -p output

# Generate lexer/parser and compiler executable
RUN bison -d parser.y && \
    flex lexer.l && \
    gcc parser.tab.c lex.yy.c -o output/parser

# Render provides PORT
EXPOSE 10000

# Start Flask application
CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT:-10000} app:app"]