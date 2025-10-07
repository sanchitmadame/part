#!/bin/bash

set -e

# Resolve paths relative to this script so it works from any CWD
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
CORE_COMPOSE="$PROJECT_ROOT/docker-compose.yml"
TOOLS_COMPOSE="$PROJECT_ROOT/docker-compose.tools.yml"
TOOLS=(mailhog flower pgadmin redis-commander)
BUILDKIT=1

main_menu() {
  while true; do
    echo "\n==== Docker Dev Menu ===="
    echo "1. Build images"
    echo "2. Start services"
    echo "3. Prune/cleanup"
    echo "4. Settings"
    echo "5. Exit"
    echo -n "Select an option [1-5]: "
    read -r CHOICE
    case $CHOICE in
      1) build_menu ;;
      2) start_menu ;;
      3) prune_menu ;;
      4) settings_menu ;;
      5) echo "Exiting."; exit 0 ;;
      *) echo "Invalid option. Please select 1-5." ;;
    esac
  done
}

build_menu() {
  while true; do
    echo "\n-- Build Images -- (BuildKit: ${BUILDKIT:+ON})"
    echo "1. Build core only"
    echo "2. Build all tools"
    echo "3. Build core + selected tools"
    echo "4. Back to main menu"
    echo -n "Select an option [1-4]: "
    read -r CHOICE
    case $CHOICE in
      1)
        CMD="DOCKER_BUILDKIT=$BUILDKIT docker-compose -f $CORE_COMPOSE build"
        echo "[RUN] $CMD"
        eval $CMD
        ;;
      2)
        CMD="DOCKER_BUILDKIT=$BUILDKIT docker-compose -f $CORE_COMPOSE -f $TOOLS_COMPOSE build"
        echo "[RUN] $CMD"
        eval $CMD
        ;;
      3)
        PROFILES=()
        for TOOL in "${TOOLS[@]}"; do
          echo -n "Include $TOOL? [y/N]: "
          read -r INC
          if [[ "$INC" =~ ^[Yy]$ ]]; then
            PROFILES+=(--profile $TOOL)
          fi
        done
        if [ ${#PROFILES[@]} -eq 0 ]; then
          CMD="DOCKER_BUILDKIT=$BUILDKIT docker-compose -f $CORE_COMPOSE build"
        else
          CMD="DOCKER_BUILDKIT=$BUILDKIT docker-compose -f $CORE_COMPOSE -f $TOOLS_COMPOSE ${PROFILES[*]} build"
        fi
        echo "[RUN] $CMD"
        eval $CMD
        ;;
      4) return ;;
      *) echo "Invalid option. Please select 1-4." ;;
    esac
  done
}

start_menu() {
  while true; do
    echo "\n-- Start Services --"
    echo "1. Start core only"
    echo "2. Start all tools"
    echo "3. Start core + selected tools"
    echo "4. Back to main menu"
    echo -n "Select an option [1-4]: "
    read -r CHOICE
    case $CHOICE in
      1)
        CMD="docker-compose -f $CORE_COMPOSE up"
        echo "[RUN] $CMD"
        eval $CMD
        ;;
      2)
        CMD="docker-compose -f $CORE_COMPOSE -f $TOOLS_COMPOSE --profile tools up"
        echo "[RUN] $CMD"
        eval $CMD
        ;;
      3)
        PROFILES=()
        for TOOL in "${TOOLS[@]}"; do
          echo -n "Include $TOOL? [y/N]: "
          read -r INC
          if [[ "$INC" =~ ^[Yy]$ ]]; then
            PROFILES+=(--profile $TOOL)
          fi
        done
        if [ ${#PROFILES[@]} -eq 0 ]; then
          CMD="docker-compose -f $CORE_COMPOSE up"
        else
          CMD="docker-compose -f $CORE_COMPOSE -f $TOOLS_COMPOSE ${PROFILES[*]} up"
        fi
        echo "[RUN] $CMD"
        eval $CMD
        ;;
      4) return ;;
      *) echo "Invalid option. Please select 1-4." ;;
    esac
  done
}

prune_menu() {
  while true; do
    echo "\n-- Prune/Cleanup --"
    echo "1. Prune all Docker resources (global)"
    echo "2. Remove all containers/images/volumes for this project only"
    echo "3. Back to main menu"
    echo -n "Select an option [1-3]: "
    read -r CHOICE
    case $CHOICE in
      1)
        echo "[INFO] Pruning all Docker resources (including volumes)..."
        docker system prune --volumes
        ;;
      2)
        echo "[INFO] Stopping and removing all containers/images/volumes for this project..."
        docker-compose -f $CORE_COMPOSE -f $TOOLS_COMPOSE down --volumes --rmi all
        ;;
      3) return ;;
      *) echo "Invalid option. Please select 1-3." ;;
    esac
  done
}

settings_menu() {
  while true; do
    echo "\n-- Settings --"
    echo "1. Toggle BuildKit (currently: ${BUILDKIT:+ON})"
    echo "2. Back to main menu"
    echo -n "Select an option [1-2]: "
    read -r CHOICE
    case $CHOICE in
      1)
        if [ "$BUILDKIT" = "1" ]; then
          BUILDKIT=0
          echo "BuildKit is now OFF."
        else
          BUILDKIT=1
          echo "BuildKit is now ON."
        fi
        ;;
      2) return ;;
      *) echo "Invalid option. Please select 1-2." ;;
    esac
  done
}

main_menu 