from src.classifier import CONFIG_ERROR, NETWORK_ERROR, DEPENDENCY_READINESS, UNKNOWN

# Recommendations for each failure class
RECOMMENDATIONS = {
    CONFIG_ERROR: {
        "causes": [
            "A required environment variable is missing (e.g. DATABASE_URL)",
            "Wrong or missing value in your .env file",
            "Environment variable defined in code but not in docker-compose.yml",
        ],
        "steps": [
            "Check your docker-compose.yml for missing environment variables",
            "Make sure your .env file exists and has all required values",
            "Compare your app's required env vars with what is defined in docker-compose.yml",
            "Add the missing variable under 'environment:' in docker-compose.yml",
            "Run 'docker compose down' then 'docker compose up' after fixing",
        ],
        "example_fix": """
# Add missing environment variable in docker-compose.yml:
services:
  web:
    environment:
      - DATABASE_URL=postgresql://user:password@db:5432/myapp
      - APP_PORT=8080
"""
    },

    NETWORK_ERROR: {
        "causes": [
            "Wrong hostname used to connect to another service (e.g. wrong_db_host instead of db)",
            "DNS resolution failed because service name does not match",
            "Trying to connect to a service outside Docker network",
        ],
        "steps": [
            "Check the hostname in your DATABASE_URL or connection string",
            "Make sure the hostname matches the service name in docker-compose.yml exactly",
            "Service names in docker-compose.yml are used as hostnames inside Docker network",
            "Run 'docker compose down' then 'docker compose up' after fixing",
            "Use 'docker network ls' to check if network exists",
        ],
        "example_fix": """
# Wrong:
DATABASE_URL=postgresql://user:password@wrong_db_host:5432/myapp

# Correct (hostname must match service name in docker-compose.yml):
DATABASE_URL=postgresql://user:password@db:5432/myapp

# Your docker-compose.yml service name:
services:
  db:        <-- this name is the hostname
    image: postgres:15
"""
    },

    DEPENDENCY_READINESS: {
        "causes": [
            "App container started before database was ready to accept connections",
            "Missing healthcheck on database service",
            "Missing depends_on with health condition in docker-compose.yml",
        ],
        "steps": [
            "Add a healthcheck to your database service in docker-compose.yml",
            "Add depends_on with condition: service_healthy to your web service",
            "This makes Docker wait for db to be ready before starting web",
            "Run 'docker compose down' then 'docker compose up' after fixing",
        ],
        "example_fix": """
# Add healthcheck and depends_on in docker-compose.yml:
services:
  db:
    image: postgres:15
    environment:
      - POSTGRES_PASSWORD=secret
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 5s
      timeout: 5s
      retries: 5

  web:
    image: python:3.11-slim
    depends_on:
      db:
        condition: service_healthy
"""
    },

    UNKNOWN: {
        "causes": [
            "Container crashed but cause is not clear from logs",
            "Application level error not related to config or network",
            "Possible out of memory or resource issue",
        ],
        "steps": [
            "Check full container logs: docker compose logs web",
            "Check container exit code for clues",
            "Try running container interactively: docker compose run web bash",
            "Check if there are any recent code changes that could cause crashes",
            "Check system resources: CPU and memory usage",
        ],
        "example_fix": """
# Check full logs:
docker compose logs --tail=100 web

# Run interactively to debug:
docker compose run --rm web bash
"""
    }
}


def get_recommendations(classification_result):
    """Get recommendations based on failure class"""
    failure_class = classification_result.get("failure_class")

    if failure_class is None:
        return {
            "container": classification_result.get("container"),
            "status": "healthy",
            "message": "No issues found. Container is running normally."
        }

    rec = RECOMMENDATIONS.get(failure_class, RECOMMENDATIONS[UNKNOWN])

    return {
        "container": classification_result.get("container"),
        "failure_class": failure_class,
        "confidence": classification_result.get("confidence"),
        "exit_code": classification_result.get("exit_code"),
        "restart_count": classification_result.get("restart_count"),
        "evidence": classification_result.get("evidence", []),
        "top_causes": rec["causes"],
        "fix_steps": rec["steps"],
        "example_fix": rec["example_fix"],
    }


def get_all_recommendations(classification_results):
    """Get recommendations for all containers"""
    return [get_recommendations(result) for result in classification_results]