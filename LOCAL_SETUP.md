# Local Development Setup Guide

This guide provides instructions for setting up and running the Privacy Aware Vault application on your local machine using Docker.

## Prerequisites

- **Docker:** You must have Docker and Docker Compose installed. You can download them from the [official Docker website](https://www.docker.com/products/docker-desktop).
- **Git:** To clone the repository.

## Getting Started

1.  **Clone the Repository**

    ```bash
    git clone <repository-url>
    cd <repository-name>
    ```

2.  **Build and Run the Services**

    Navigate to the root directory of the project (where the `docker-compose.yml` file is located) and run the following command:

    ```bash
    docker-compose up --build
    ```

    -   `--build`: This flag forces Docker to rebuild the images from the Dockerfiles. It's good practice to use it the first time you run the services or after making changes to the code or dependencies.

    This command will:
    -   Build the Docker image for the `documents_service`.
    -   Pull the official PostgreSQL 13 image for the database.
    -   Start containers for both services.
    -   Create a persistent volume for the database to store its data.
    -   Connect both containers to a shared network.

3.  **Verify the Services are Running**

    Once the containers are up and running, you can verify their status.

    -   **Documents Service:**
        -   The FastAPI service will be accessible at `http://localhost:8000`.
        -   You can access the health check endpoint at `http://localhost:8000/health`.
        -   The automatically generated Swagger UI for API documentation will be available at `http://localhost:8000/docs`.

    -   **Database Service:**
        -   The PostgreSQL database will be running and accessible on `localhost:5432`. You can connect to it using a database client like `psql` or DBeaver with the credentials from the `docker-compose.yml` file (user: `user`, password: `password`, database: `privacyvault`).

4.  **Accessing the API**

    With the services running, you can interact with the API.

    -   **Swagger UI:** The easiest way to test the endpoints is through the interactive Swagger documentation at [http://localhost:8000/docs](http://localhost:8000/docs).
    -   **cURL:** You can also use a tool like `curl` or Postman.
        -   **List Documents:**
            ```bash
            curl -X GET "http://localhost:8000/api/v1/documents" -H "accept: application/json"
            ```
        -   **Upload a Document:**
            ```bash
            touch test.txt
            curl -X POST "http://localhost:8000/api/v1/documents" \
                 -H "accept: application/json" \
                 -H "Content-Type: multipart/form-data" \
                 -F "file=@test.txt;type=text/plain" \
                 -F "title=My Test Document"
            ```

5.  **Stopping the Services**

    To stop the running containers, press `Ctrl+C` in the terminal where `docker-compose up` is running.

    To stop and remove the containers, you can run:

    ```bash
    docker-compose down
    ```

    If you want to remove the database volume as well (deleting all data), run:

    ```bash
    docker-compose down -v
    ```

## Next Steps

With the backend running, you can now proceed to set up and run the frontend application, which will interact with these services.
