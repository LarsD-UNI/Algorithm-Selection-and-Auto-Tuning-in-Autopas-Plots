#!/bin/bash

# Directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# Paths (adjust if needed)
MD_FLEXIBLE_DIR="/home/larsd/dokumente/Master2/AutoPas/build/examples/md-flexible"
YAML_ROOT="/home/larsd/dokumente/Master2/Algorithm-Selection-and-Auto-Tuning-in-Autopas-Plots/FindingParameters/NumParticles"
OUTPUT_FILE="${SCRIPT_DIR}/simulation_results_NumParticles_EL.txt"

# Number of runs per particle count
RUNS=3

# Containers and YAML files in the desired order
CONTAINERS=("LinkedCells" "VerletClusterLists")
FILES=(
    "explodingLiquid_1000.yaml"
    "explodingLiquid_6000.yaml"
    "explodingLiquid_11000.yaml"
    "explodingLiquid_15000.yaml"
    "explodingLiquid_20000.yaml"
    "explodingLiquid_30000.yaml"
)

# Change into the target directory
cd "$MD_FLEXIBLE_DIR" || {
    echo "ERROR: Directory '$MD_FLEXIBLE_DIR' not found."
    exit 1
}

# Clear old output file or create a new one
> "$OUTPUT_FILE"

for container in "${CONTAINERS[@]}"; do
    for file in "${FILES[@]}"; do
        yaml_path="${YAML_ROOT}/${container}/${file}"

        if [[ ! -f "$yaml_path" ]]; then
            echo "WARNING: File '$yaml_path' not found – skipping." | tee -a "$OUTPUT_FILE"
            continue
        fi

        for ((run=1; run<=RUNS; run++)); do
            echo "Starting ${container}/${file} (Run ${run}/${RUNS})..."

            {
                echo "=========================================="
                echo "CONTAINER: ${container} | FILE: ${file} | RUN: ${run}/${RUNS} | DATE: $(date)"
                echo "=========================================="
            } >> "$OUTPUT_FILE"

            # Start simulation and append stdout + stderr
            if ! ./md-flexible --no-progress-bar --yaml-filename "$yaml_path" >> "$OUTPUT_FILE" 2>&1; then
                echo "WARNING: Run ${container}/${file} (Run ${run}/${RUNS}) exited with an error!" | tee -a "$OUTPUT_FILE"
            fi

            echo "" >> "$OUTPUT_FILE"
        done
    done
done

echo "Done! All results have been saved to '$OUTPUT_FILE'."
