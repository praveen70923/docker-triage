# Failure classes
CONFIG_ERROR = "CONFIG_ERROR"
NETWORK_ERROR = "NETWORK_ERROR"
DEPENDENCY_READINESS = "DEPENDENCY_READINESS"
UNKNOWN = "UNKNOWN"

# Rules - keywords we look for in logs
CONFIG_ERROR_KEYWORDS = [
    "environment variable",
    "env var",
    "missing required",
    "not set",
    "undefined variable",
    "keyerror",
    "no such file or directory",
    "invalid configuration",
    "yaml",
    "permission denied",
    "port is already allocated",
    "address already in use",
]

NETWORK_ERROR_KEYWORDS = [
    "dns resolution failed",
    "name or service not known",
    "nodename nor servname provided",
    "temporary failure in name resolution",
    "no such host",
    "connection refused",
    "network unreachable",
    "gaierror",
    "errno -2",
    "wrong_db_host",
    "could not resolve",
]

DEPENDENCY_READINESS_KEYWORDS = [
    "connection refused",
    "could not connect to database",
    "database is not ready",
    "db not ready",
    "waiting for database",
    "connection timed out",
    "dial tcp",
    "connect_ex",
    "db:5432",
    "postgres:5432",
    "mysql:3306",
    "redis:6379",
]


def check_missing_env(container_data):
    """Check if a required environment variable is missing"""
    logs = container_data.get("logs", [])
    compose_config = container_data.get("compose_config", {})

    # Check logs for missing env var signs
    for line in logs:
        line_lower = line.lower()
        if any(k in line_lower for k in CONFIG_ERROR_KEYWORDS):
            return True

    # Check if exit code is 1 and no DATABASE_URL in env vars
    info = container_data.get("info", {})
    env_vars = container_data.get("env_vars", {})
    if info.get("exit_code") == 1:
        if "DATABASE_URL" not in env_vars and "database_url" not in [k.lower() for k in env_vars]:
            return True

    return False


def check_network_error(container_data):
    """Check if there is a network/DNS error"""
    logs = container_data.get("logs", [])

    for line in logs:
        line_lower = line.lower()
        if any(k in line_lower for k in NETWORK_ERROR_KEYWORDS):
            return True

    return False


def check_dependency_readiness(container_data):
    """Check if the container failed because a dependency wasn't ready"""
    logs = container_data.get("logs", [])
    info = container_data.get("info", {})

    # High restart count means it keeps trying and failing
    if info.get("restart_count", 0) >= 3:
        for line in logs:
            line_lower = line.lower()
            if any(k in line_lower for k in DEPENDENCY_READINESS_KEYWORDS):
                return True

    # Also check logs directly
    for line in logs:
        line_lower = line.lower()
        if any(k in line_lower for k in DEPENDENCY_READINESS_KEYWORDS):
            return True

    return False


def get_evidence_lines(logs, keywords):
    """Find log lines that match our keywords as evidence"""
    evidence = []
    for line in logs:
        line_lower = line.lower()
        if any(k in line_lower for k in keywords):
            if line.strip() and line not in evidence:
                evidence.append(line.strip())
    return evidence[:5]  # Return max 5 evidence lines


def classify_container(container_data):
    """Main classifier - figures out what went wrong"""
    info = container_data.get("info", {})
    logs = container_data.get("logs", [])

    # Only classify failed containers
    exit_code = info.get("exit_code", 0)
    status = info.get("status", "")
    restart_count = info.get("restart_count", 0)

    is_failed = (
        exit_code != 0 or
        status in ["exited", "restarting"] or
        restart_count > 0
    )

    if not is_failed:
        return {
            "container": info.get("name"),
            "failure_class": None,
            "confidence": None,
            "evidence": [],
            "message": "Container is healthy"
        }

    # Check network error FIRST (most specific)
    if check_network_error(container_data):
        evidence = get_evidence_lines(logs, NETWORK_ERROR_KEYWORDS)
        return {
            "container": info.get("name"),
            "failure_class": NETWORK_ERROR,
            "confidence": "HIGH",
            "evidence": evidence,
            "exit_code": exit_code,
            "restart_count": restart_count,
        }

    # Check dependency readiness
    if check_dependency_readiness(container_data):
        evidence = get_evidence_lines(logs, DEPENDENCY_READINESS_KEYWORDS)
        return {
            "container": info.get("name"),
            "failure_class": DEPENDENCY_READINESS,
            "confidence": "HIGH",
            "evidence": evidence,
            "exit_code": exit_code,
            "restart_count": restart_count,
        }

    # Check config error
    if check_missing_env(container_data):
        evidence = get_evidence_lines(logs, CONFIG_ERROR_KEYWORDS)
        return {
            "container": info.get("name"),
            "failure_class": CONFIG_ERROR,
            "confidence": "MEDIUM",
            "evidence": evidence,
            "exit_code": exit_code,
            "restart_count": restart_count,
        }

    # Unknown failure
    return {
        "container": info.get("name"),
        "failure_class": UNKNOWN,
        "confidence": "LOW",
        "evidence": logs[-3:] if logs else [],
        "exit_code": exit_code,
        "restart_count": restart_count,
    }


def classify_project(collected_data):
    """Classify all containers in a project"""
    results = []
    containers = collected_data.get("containers", [])

    for container_data in containers:
        # Merge container data with compose config for full context
        container_data["compose_config"] = collected_data.get("compose_config", {})
        result = classify_container(container_data)
        results.append(result)

    return results