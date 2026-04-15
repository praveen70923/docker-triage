import docker
import yaml
import os
import re

def get_docker_client():
    """Connect to Docker"""
    try:
        client = docker.from_env()
        client.ping()
        return client
    except Exception as e:
        print(f"Error connecting to Docker: {e}")
        return None


def collect_container_logs(container, tail=50):
    """Get last 50 lines of logs from a container"""
    try:
        logs = container.logs(tail=tail).decode("utf-8", errors="replace")
        return logs.strip().split("\n") if logs.strip() else []
    except Exception as e:
        return [f"Error collecting logs: {e}"]


def collect_container_info(container):
    """Get exit code, restart count, status of a container"""
    try:
        container.reload()
        attrs = container.attrs

        state = attrs.get("State", {})
        restart_count = attrs.get("RestartCount", 0)
        exit_code = state.get("ExitCode", 0)
        status = state.get("Status", "unknown")
        error = state.get("Error", "")

        return {
            "name": container.name,
            "status": status,
            "exit_code": exit_code,
            "restart_count": restart_count,
            "error": error,
        }
    except Exception as e:
        return {
            "name": container.name,
            "status": "unknown",
            "exit_code": -1,
            "restart_count": 0,
            "error": str(e),
        }


def collect_container_stats(container):
    """Get CPU and memory usage"""
    try:
        stats = container.stats(stream=False)

        # Calculate CPU percentage
        cpu_delta = stats["cpu_stats"]["cpu_usage"]["total_usage"] - \
                    stats["precpu_stats"]["cpu_usage"]["total_usage"]
        system_delta = stats["cpu_stats"].get("system_cpu_usage", 0) - \
                       stats["precpu_stats"].get("system_cpu_usage", 0)
        cpu_percent = (cpu_delta / system_delta * 100) if system_delta > 0 else 0.0

        # Calculate memory usage
        memory_usage = stats["memory_stats"].get("usage", 0)
        memory_limit = stats["memory_stats"].get("limit", 1)
        memory_percent = (memory_usage / memory_limit) * 100

        return {
            "cpu_percent": round(cpu_percent, 2),
            "memory_usage_mb": round(memory_usage / (1024 * 1024), 2),
            "memory_percent": round(memory_percent, 2),
        }
    except Exception as e:
        return {
            "cpu_percent": 0.0,
            "memory_usage_mb": 0.0,
            "memory_percent": 0.0,
        }


def sanitize_env_vars(env_list):
    """Hide sensitive values like passwords and secrets"""
    sensitive_keys = ["password", "secret", "key", "token", "auth", "credential"]
    sanitized = {}

    for item in env_list or []:
        if "=" in item:
            key, value = item.split("=", 1)
            is_sensitive = any(s in key.lower() for s in sensitive_keys)
            sanitized[key] = "***HIDDEN***" if is_sensitive else value
        else:
            sanitized[item] = ""

    return sanitized


def collect_compose_config(compose_path):
    """Read and parse docker-compose.yml file"""
    try:
        with open(compose_path, "r") as f:
            config = yaml.safe_load(f)
        return config
    except FileNotFoundError:
        return {"error": f"docker-compose.yml not found at {compose_path}"}
    except yaml.YAMLError as e:
        return {"error": f"YAML parse error: {e}"}


def collect_all(compose_dir):
    """Main function - collects everything from a compose project"""
    client = get_docker_client()
    if not client:
        return None

    compose_path = os.path.join(compose_dir, "docker-compose.yml")
    compose_config = collect_compose_config(compose_path)

    # Get project name from folder name
    project_name = os.path.basename(compose_dir).replace("-", "_").replace(" ", "_")

    # Find all containers for this project
    all_containers = client.containers.list(all=True)
    project_containers = [
        c for c in all_containers
        if project_name in c.name
    ]

    results = []

    for container in project_containers:
        info = collect_container_info(container)
        logs = collect_container_logs(container)

        # Get env vars and sanitize them
        env_vars = container.attrs.get("Config", {}).get("Env", [])
        sanitized_env = sanitize_env_vars(env_vars)

        # Only collect stats for running containers
        stats = {}
        if info["status"] == "running":
            stats = collect_container_stats(container)

        results.append({
            "info": info,
            "logs": logs,
            "env_vars": sanitized_env,
            "stats": stats,
        })

    return {
        "project_name": project_name,
        "compose_config": compose_config,
        "containers": results,
    }