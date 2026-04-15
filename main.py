import sys
import os
from src.collector import collect_all
from src.classifier import classify_project
from src.recommender import get_all_recommendations
from src.reporter import print_report


def main():
    # Get the scenario path from command line
    if len(sys.argv) < 2:
        print("Usage: python main.py <path-to-compose-folder>")
        print("Example: python main.py scenarios/missing_env")
        sys.exit(1)

    compose_dir = sys.argv[1]

    # Check if folder exists
    if not os.path.exists(compose_dir):
        print(f"Error: Folder '{compose_dir}' not found")
        sys.exit(1)

    # Check if docker-compose.yml exists
    if not os.path.exists(os.path.join(compose_dir, "docker-compose.yml")):
        print(f"Error: No docker-compose.yml found in '{compose_dir}'")
        sys.exit(1)

    print(f"🔍 Collecting data from {compose_dir}...")

    # Step 1 - Collect
    collected_data = collect_all(compose_dir)
    if not collected_data:
        print("Error: Could not collect data. Is Docker running?")
        sys.exit(1)

    if not collected_data["containers"]:
        print("No containers found. Make sure the containers are running.")
        print(f"Run: docker compose -f {compose_dir}/docker-compose.yml up -d")
        sys.exit(1)

    # Step 2 - Classify
    classification_results = classify_project(collected_data)

    # Step 3 - Recommend
    recommendations = get_all_recommendations(classification_results)

    # Step 4 - Report
    print_report(collected_data["project_name"], recommendations)


if __name__ == "__main__":
    main()