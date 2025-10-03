# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

XBOS2_SFTP_TDCC is a FastAPI-based service that processes TDCC (Taiwan Depository & Clearing Corporation) file transfer requests. The system handles XML messages via SOAP/REST APIs, processes them through specific business logic handlers, generates response files, and uploads them to SFTP servers.

## Development Commands

### Docker Environment
```bash
# Start all services (API + SFTP server)
docker-compose up -d
podman-compose up -d

# Build without cache
docker-compose build --no-cache
podman-compose build --no-cache

# Stop and remove volumes
docker-compose down -v
podman-compose down -v

# Complete rebuild and start
docker-compose down -v && docker-compose build --no-cache && docker-compose up -d
podman-compose down -v && podman-compose build --no-cache && podman-compose up -d

# View services and logs
docker-compose ps && docker-compose logs -f
podman-compose ps && podman-compose logs -f
```

### Python Development
```bash
# Run the FastAPI application directly
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Run with Python
python app/main.py
```

### Code Quality
```bash
# Format code (configured for 120 char line length)
black .

# Sort imports
isort .

# Lint code (configured to ignore docstring requirements)
pylint app/ --max-line-length=120
```

### Deployment Commands

#### Remote Deployment to Server
```bash
# Copy entire project to remote server (password: kway;;hts)
scp -r ./XBOS2_SFTP_TDCC root@172.16.53.159:/opt/xinray

# Sync with rsync (excluding docs and git)
rsync -avz --exclude 'docs/' --exclude '.git/' ./ root@172.16.53.159:/opt/xinray/XBOS2_SFTP_TDCC/
```

#### Server Operations
```bash
# Stop services and remove volumes
podman-compose down -v

# Build services
podman-compose build --no-cache

# Start services in detached mode
podman-compose up -d

# Check service status
podman-compose ps

# View logs
podman-compose logs -f
```

### Daily File Operations
```bash
# Manual daily file update trigger
curl -X POST http://172.16.53.159:8000/sftp/update-daily-files

# Local development
curl -X POST http://localhost:8000/sftp/update-daily-files

# Clean SFTP directory
curl -X DELETE "http://localhost:8000/sftp/delete-all-files?remote_path=/files"
```

### Service Endpoints
- API Service: http://localhost:8000 (Production: http://172.16.53.159:8000)
- SFTP Server: localhost:2222 (user: tdcc, password: tdcc123)
- Health Check: http://localhost:8000/health
- Supported Functions: http://localhost:8000/supported-functions

## Architecture Overview

### Core Components

1. **Handler Factory Pattern** (`app/core/handler_factory.py`)
   - Centralized registry for all business function handlers
   - Maps function codes (e.g., "165F_FTP") to handler classes
   - Currently supports 12 download and 7 upload TDCC function codes

2. **Dual Handler Architecture** (`app/handlers/`)
   - **Download Handlers** (`download/`): Inherit from `BaseHandler` for file retrieval
   - **Upload Handlers** (`upload/`): Inherit from `BaseUploadHandler` for data submission
   - Each handler processes specific TDCC business functions

3. **Template-Based XML Processing**
   - **Download Templates**: `config/xml_templates/download/` with inheritance from `download_common_fields.yaml`
   - **Upload Templates**: `config/xml_templates/upload/` with inheritance from `upload_common_fields.yaml`
   - YAML-based with field mapping, validation, and default values

4. **SFTP Integration** (`app/services/sftp_service.py`)
   - Handles file uploads to remote SFTP servers
   - Directory management and batch operations
   - Configured via environment variables

5. **SOAP/REST Dual Interface**
   - **Download endpoints**: Process `autoftpfun` field (format: `{number}F_FTP`)
   - **Upload endpoints**: Process `MsgName` attribute (format: `{number}`)
   - Smart XML parsing with fallback detection

### Data Flow

#### Download Flow (取得檔案)
1. **Request Reception**: XML messages received via SOAP or REST
2. **Function Detection**: Extract `autoftpfun` business function code
3. **Field Validation**: Unified field validation using `XMLFieldValidator.validate_complete_field_set`
   - **Missing File-Composition Fields**: Dynamically determined from template `file_naming.options_included` + base fields (BrokerNo, TxCod, FileNo)
     - Return SOAP error only, no file generation
   - **Missing Non-File-Composition Fields**: Return SOAP error + generate error XML file + SFTP upload
   - **Unknown/Undefined Fields**: Return SOAP error + generate error XML file + SFTP upload
4. **Handler Selection**: Factory selects appropriate `FPC{number}Handler`
5. **Template Processing**: XML parsed using YAML templates to Python models (only if validation passed)
6. **File Processing**: Handler processes resource files and generates ZIP responses
7. **SFTP Upload**: Generated files uploaded to configured SFTP server with 2-second delay
8. **Response**: Standard "交易訊息格式檢核回覆" format with StatusCode 0/1

**Error File Naming Convention**: `{BrokerNo}_{TxCod}_{YYYYMMDD}_{Options}_{FileNo}.xml`
**Response Format**: Uses TDCC standard "交易訊息格式檢核回覆" instead of complex business response

**Supported Download Functions**: All 13 download functions use the unified validation logic:
- **FPC165** (存券交易日結資料): Option1 + Option2
- **FPC167** (權益工具明細): Option1 only
- **FPC180** (融資融券資料): Option1 only
- **FPC182** (借券明細資料): Option1 only
- **FPC185** (庫存股明細): Option1 + Option2
- **FPC374** (ETF/ETN明細): Option1 only
- **FPC781** (投資組合保證金): Option1 only
- **FPC783** (結算擔保品): Option1 only
- **FPCA68** (借券明細轉換): Option1 only
- **FPCB02** (擔保品維持比率): Option1 + Option2
- **FPCB98** (投組保證金明細): Option1 only
- **FPCB99** (投組保證金彙總): Option1 only
- **FPCK17** (實物交割明細): Option1 only

#### Upload Flow (要求檔案)
1. **Request Reception**: XML messages with `MsgName` attribute
2. **Handler Selection**: Factory selects appropriate `STP{number}Handler`
3. **Validation**: Template-based validation (required fields, formats, business rules)
4. **Processing**: Execute business logic and data processing
5. **XML Response**: Generate standard TDCC-compliant XML response
6. **Response**: Return success/failure XML message

### Configuration Structure

- **Settings**: `config/settings.py` - Pydantic-based configuration with environment variable support
- **XML Templates**: `config/xml_templates/` - YAML-based template definitions with inheritance
- **Resource Files**: `resources/dynamic/` and `resources/static/` - Sample/reference data files

### Key Services

- **Daily Upload Service**: Automated scheduled task (3:00 AM) for batch file uploads
- **XML Template Managers**: Separate managers for Download and Upload XML processing
- **SOAP Service**: Processes SOAP envelope and generates compliant responses
- **File Matcher**: Matches and processes files based on TDCC naming patterns

## Handler Development

### Creating New Download Handlers

1. Create handler class in `app/handlers/download/` inheriting from `BaseHandler`
2. Implement required methods: `process_request()`, `generate_response_file()`
3. Register in `HandlerFactory._handlers` dictionary with format `"{number}F_FTP": FPC{number}Handler`
4. Create corresponding YAML template in `config/xml_templates/download/fpc{number}_template.yaml`
5. Ensure template extends `./download_common_fields.yaml`

### Creating New Upload Handlers

1. Create handler class in `app/handlers/upload/` inheriting from `BaseUploadHandler`
2. Implement required methods: `validate_request()`, `process_upload()`
3. Register using `HandlerFactory.register_upload_handler("{number}", STP{number}Handler)`
4. Create corresponding YAML template in `config/xml_templates/upload/stp{number}_template.yaml`
5. Ensure template extends `./upload_common_fields.yaml`

### Template Configuration

Templates support inheritance and include:
- Field mappings from XML tags to Python model fields (automatic snake_case conversion)
- Required field validation with business logic rules
- Default values and conditional overrides
- Response message templates for success/error scenarios

## File Management

### Resource Organization
- **`resources/static/`**: Reference files that change infrequently
- **`resources/dynamic/`**: Files updated regularly
- **`data/daily/`**: Temporary processing directory for daily operations
- **`data/files/`**: Generated response files for API processing

### TDCC File Naming Convention
Standard format: `{BrokerID}_{FileCode}_{YYYYMMDD}_{Options}_{Sequence}_999999.txt`
- Daily service automatically updates date portion
- Options determine file variations (e.g., `1_1` for specific market types)
- Sequence numbers managed automatically

### Daily Upload Workflow
1. **Clean**: Clear SFTP directory and local `data/daily/`
2. **Copy**: Copy files from `resources/static/` to `data/daily/`
3. **Rename**: Update date in filenames to current date
4. **Compress**: Create individual ZIP files for each TXT file
5. **Upload**: Batch upload all ZIPs to SFTP server
6. **Schedule**: Automatic execution at 3:00 AM daily

## Testing and Sample Data

The `resources/` directory contains sample TDCC files organized by:
- **`dynamic/`**: Files that change frequently (market data, transactions)
- **`static/`**: Reference/lookup files (static configurations)

File naming follows TDCC convention with test suffix `_999999.txt`

## Environment Variables

Key configuration via environment variables (see `config/settings.py`):
- `SFTP_HOST`, `SFTP_PORT`, `SFTP_USER`, `SFTP_PASS`: SFTP connection settings
- `API_HOST`, `API_PORT`, `API_DEBUG`: API server configuration
- Configured in `docker-compose.yml` for container deployment

## Logging

Structured logging with loguru:
- Console output at INFO level for real-time monitoring
- File logging at DEBUG level with 30-day retention
- Logs stored in `logs/app.log` with daily rotation
- Comprehensive error tracking and service status logging

## API Endpoints

### XML Processing
- **POST** `/process-xml/download-xml`: File-based download XML processing
- **POST** `/process-xml/download-text`: Direct XML text download processing  
- **POST** `/process-xml/upload-xml`: File-based upload XML processing
- **POST** `/process-xml/upload-xml-text`: Direct XML text upload processing

### SFTP Management
- **POST** `/sftp/update-daily-files`: Manual trigger for daily file update
- **DELETE** `/sftp/delete-all-files`: Clean SFTP directory

### System Information
- **GET** `/health`: Service health check
- **GET** `/supported-functions`: List all supported TDCC function codes
- **GET** `/`: Service information and status

## Container Architecture

### Services
- **tdcc-api**: Main FastAPI application with auto-reload for development
- **sftp-server**: OpenSSH SFTP server using `atmoz/sftp` image
- **init-permissions**: Automatic SFTP directory permission setup

### Volumes and Networking
- Shared `tdcc-network` for inter-service communication
- Volume mounts for persistent data and configuration
- Automatic permission setup for SFTP directory (UID 1001)

### Port Configuration
- **8000**: FastAPI application (HTTP)
- **2222**: SFTP server (SSH/SFTP)

This architecture provides a robust, scalable solution for TDCC file processing with comprehensive error handling, flexible configuration, and automated daily operations.