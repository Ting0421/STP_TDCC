# XBOS2_SFTP_TDCC

TDCC (Taiwan Depository & Clearing Corporation) SFTP service for automated file transfer processing. This FastAPI-based service handles XML messages via SOAP/REST APIs, processes them through business logic handlers, and manages file uploads to SFTP servers.

## Quick Start

### Local Development

```bash
# Build and start all services
docker-compose build --no-cache
docker-compose up -d

# Or complete rebuild
docker-compose down -v ; docker-compose build --no-cache ; docker-compose up -d
```

### Using Podman

```bash
# Build and start with Podman
podman-compose build --no-cache
podman-compose up -d

# Or complete rebuild
podman-compose down -v && podman-compose build --no-cache && podman-compose up -d
```

## Deployment to Server

### Copy Project to Remote Server

**Server Password**: `kway;;hts`

```bash
# Option 1: Using scp
scp -r ./XBOS2_SFTP_TDCC root@172.16.53.159:/opt/xinray

# Option 2: Using rsync (excludes docs and git)
rsync -avz --exclude 'docs/' --exclude '.git/' ./ root@172.16.53.159:/opt/xinray/XBOS2_SFTP_TDCC/
```

### Server Operations

#### Stop Services

```bash
podman-compose down -v
```

#### Build Services

```bash
podman-compose build --no-cache
```

#### Start Services

```bash
podman-compose up -d
```

#### Monitor Services

```bash
# Check service status
podman-compose ps

# View logs
podman-compose logs -f
```

## Daily File Operations

### Manual Daily Update

Trigger the daily file update process manually:

```bash
# Production server
curl -X POST http://172.16.53.159:8000/sftp/update-daily-files

# Local development
curl -X POST http://localhost:8000/sftp/update-daily-files
```

### SFTP Directory Management

```bash
# Clean SFTP directory
curl -X DELETE "http://172.16.53.159:8000/sftp/delete-all-files?remote_path=/files"
```

## Service Endpoints

- **API Service**: http://172.16.53.159:8000 (Production) / http://localhost:8000 (Local)
- **SFTP Server**: localhost:2222 (credentials: tdcc/tdcc123)
- **Health Check**: `/health`
- **Supported Functions**: `/supported-functions`

## Architecture

### Core Components

- **Handler Factory**: Manages business function handlers for different TDCC codes
- **XML Templates**: YAML-based template system for XML processing
- **SFTP Integration**: Automated file upload/download operations
- **Daily Scheduler**: Automatic file processing at 3:00 AM

### Supported Functions

- **Download Functions**: `{number}F_FTP` format (e.g., 165F_FTP) - File retrieval from TDCC
- **Upload Functions**: `{number}` format (e.g., 140) - Data submission to TDCC

## Development

See [CLAUDE.md](./CLAUDE.md) for detailed development guidelines, architecture documentation, and handler creation instructions.
