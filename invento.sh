#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

ensure_env() {
  if [[ ! -f "$ROOT_DIR/.env" ]]; then
    echo "Warning: .env not found at $ROOT_DIR/.env"
    echo "Copy .env.example to .env and configure DATABASE_URL first."
    exit 1
  fi
}

resolve_uv() {
  if command -v uv >/dev/null 2>&1; then
    UV_CMD=(uv)
  elif command -v python >/dev/null 2>&1 && python -m uv --version >/dev/null 2>&1; then
    UV_CMD=(python -m uv)
  elif command -v python3 >/dev/null 2>&1 && python3 -m uv --version >/dev/null 2>&1; then
    UV_CMD=(python3 -m uv)
  else
    echo "Error: uv is not installed (and 'python -m uv' unavailable)."
    exit 1
  fi
}

start_dev() {
  ensure_env
  resolve_uv
  command -v npm >/dev/null 2>&1 || { echo "Error: npm is not installed."; exit 1; }

  if [[ ! -d "$ROOT_DIR/api/.venv" ]]; then
    echo "Setting up API environment..."
    (cd "$ROOT_DIR/api" && "${UV_CMD[@]}" sync --dev)
  fi

  if [[ ! -d "$ROOT_DIR/UI/node_modules" ]]; then
    echo "Installing UI dependencies..."
    (cd "$ROOT_DIR/UI" && npm ci)
  fi

  cleanup() {
    echo ""
    echo "Stopping API and UI..."
    kill "${API_PID:-}" "${UI_PID:-}" 2>/dev/null || true
    wait "${API_PID:-}" "${UI_PID:-}" 2>/dev/null || true
  }
  trap cleanup EXIT INT TERM

  echo "Starting API on http://localhost:8000 ..."
  (cd "$ROOT_DIR/api" && exec "${UV_CMD[@]}" run python -m uvicorn app.main:app --reload --reload-dir app --host 0.0.0.0 --port 8000) &
  API_PID=$!

  echo "Starting UI on http://localhost:5173 ..."
  (cd "$ROOT_DIR/UI" && exec npm run dev) &
  UI_PID=$!

  wait "$API_PID" "$UI_PID"
}

start_docker() {
  ensure_env
  command -v docker >/dev/null 2>&1 || { echo "Error: docker is not installed."; exit 1; }
  docker compose -f "$ROOT_DIR/docker/docker-compose.yml" up --build
}

backup_data() {
  ensure_env
  command -v pg_dump >/dev/null 2>&1 || { echo "Error: pg_dump is not installed."; exit 1; }
  # shellcheck disable=SC1091
  set -a; source "$ROOT_DIR/.env"; set +a
  local db_url="${DATABASE_URL:-}"
  [[ -n "$db_url" ]] || { echo "Error: DATABASE_URL is not set in .env."; exit 1; }
  db_url="${db_url/postgresql+psycopg:\/\//postgresql://}"

  local stamp dest
  stamp="$(date -u +%Y%m%dT%H%M%SZ)"
  dest="$ROOT_DIR/data/backups"
  mkdir -p "$dest"

  echo "Backing up database -> $dest/db_${stamp}.dump"
  pg_dump -Fc "$db_url" -f "$dest/db_${stamp}.dump"
  if [[ -d "$ROOT_DIR/data/uploads" ]]; then
    echo "Backing up uploads  -> $dest/uploads_${stamp}.tar.gz"
    tar -czf "$dest/uploads_${stamp}.tar.gz" -C "$ROOT_DIR/data" uploads
  fi
  echo "Backup complete."
}

restore_data() {
  ensure_env
  command -v pg_restore >/dev/null 2>&1 || { echo "Error: pg_restore is not installed."; exit 1; }
  local dump_file="${1:-}"
  [[ -f "$dump_file" ]] || { echo "Usage: ./invento.sh restore <path/to/db_*.dump> [path/to/uploads_*.tar.gz]"; exit 1; }
  local uploads_tar="${2:-}"

  # shellcheck disable=SC1091
  set -a; source "$ROOT_DIR/.env"; set +a
  local db_url="${DATABASE_URL:-}"
  [[ -n "$db_url" ]] || { echo "Error: DATABASE_URL is not set in .env."; exit 1; }
  db_url="${db_url/postgresql+psycopg:\/\//postgresql://}"

  echo "Restoring database from $dump_file ..."
  pg_restore --clean --if-exists --no-owner -d "$db_url" "$dump_file"
  if [[ -n "$uploads_tar" ]]; then
    [[ -f "$uploads_tar" ]] || { echo "Error: uploads archive not found: $uploads_tar"; exit 1; }
    echo "Restoring uploads from $uploads_tar ..."
    tar -xzf "$uploads_tar" -C "$ROOT_DIR/data"
  fi
  echo "Restore complete."
}

bump_version() {
  local current="$1" part="$2"
  local clean="${current#v}"
  local major minor patch
  IFS='.' read -r major minor patch <<< "$clean"
  case "$part" in
    major) echo "v$((major + 1)).0.0" ;;
    minor) echo "v${major}.$((minor + 1)).0" ;;
    patch) echo "v${major}.${minor}.$((patch + 1))" ;;
  esac
}

release_tag() {
  command -v git >/dev/null 2>&1 || { echo "Error: git is not installed."; exit 1; }
  cd "$ROOT_DIR"

  if [[ -n "$(git status --porcelain)" ]]; then
    echo "Warning: working tree has uncommitted changes."
    read -r -p "Continue anyway? [y/N]: " proceed
    [[ "$proceed" =~ ^[Yy]$ ]] || { echo "Aborted."; return 0; }
  fi

  local latest
  latest="$(git tag --list 'v*.*.*' --sort=-v:refname | head -n 1 || true)"
  [[ -z "$latest" ]] && latest="v0.0.0"

  local next_patch next_minor next_major
  next_patch="$(bump_version "$latest" patch)"
  next_minor="$(bump_version "$latest" minor)"
  next_major="$(bump_version "$latest" major)"

  echo ""
  echo "Latest release tag: $latest"
  echo "  1) Patch  -> $next_patch"
  echo "  2) Minor  -> $next_minor"
  echo "  3) Major  -> $next_major"
  echo "  4) Custom"
  echo "  5) Cancel"
  read -r -p "Select release version [1-5]: " choice

  local tag=""
  case "$choice" in
    1) tag="$next_patch" ;;
    2) tag="$next_minor" ;;
    3) tag="$next_major" ;;
    4) read -r -p "Enter tag (vX.Y.Z): " tag ;;
    5) echo "Cancelled."; return 0 ;;
    *) echo "Invalid selection."; return 1 ;;
  esac

  if [[ ! "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "Error: tag must match vX.Y.Z (e.g. v0.1.0)."
    return 1
  fi

  if git rev-parse "$tag" >/dev/null 2>&1; then
    echo "Error: tag '$tag' already exists."
    return 1
  fi

  read -r -p "Release message [Release $tag]: " msg
  msg="${msg:-Release $tag}"

  echo ""
  echo "About to create and push annotated tag:"
  echo "  Tag:     $tag"
  echo "  Message: $msg"
  echo "  Remote:  origin"
  read -r -p "Proceed? [y/N]: " confirm
  [[ "$confirm" =~ ^[Yy]$ ]] || { echo "Aborted."; return 0; }

  git tag -a "$tag" -m "$msg"
  git push origin "$tag"
  echo "Pushed $tag -> triggers GitHub release workflow."
}

show_menu() {
  echo ""
  echo "=== Invento CLI ==="
  echo "  1) Start dev (API + UI)"
  echo "  2) Start Docker Compose stack"
  echo "  3) Backup DB + uploads"
  echo "  4) Create & push release tag"
  echo "  5) Exit"
  read -r -p "Choose an option [1-5]: " opt

  case "$opt" in
    1) start_dev ;;
    2) start_docker ;;
    3) backup_data ;;
    4) release_tag ;;
    5) exit 0 ;;
    *) echo "Invalid option."; exit 1 ;;
  esac
}

case "${1:-menu}" in
  dev)     start_dev ;;
  docker)  start_docker ;;
  backup)  backup_data ;;
  restore) shift; restore_data "$@" ;;
  release) release_tag ;;
  menu)    show_menu ;;
  *)
    echo "Usage: ./invento.sh [dev|docker|backup|restore|release|menu]"
    exit 1
    ;;
esac
