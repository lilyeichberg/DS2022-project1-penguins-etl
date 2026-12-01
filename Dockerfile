FROM python:3.12-slim

# Links the GHCR package to the GitHub repository
LABEL org.opencontainers.image.source=https://github.com/lilyeichberg/DS2022-project1-penguins-etl
LABEL org.opencontainers.image.description="Containerized ETL pipeline for the Palmer Penguins dataset"
LABEL org.opencontainers.image.licenses=MIT

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY pytest.ini .
COPY src/ src/
COPY data/ data/
COPY tests/ tests/

# Default: run the pipeline on the sample data.
# Mount output/ from the host to keep the result.
CMD ["python", "src/etl.py", "--input", "data/sample.csv", "--output", "output/summary.csv"]
