# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

XBOS2_SFTP_TDCC is a FastAPI-based service that processes TDCC (Taiwan Depository & Clearing Corporation) file transfer requests. The system handles XML messages via SOAP/REST APIs, processes them through specific business logic handlers, generates response files, and uploads them to SFTP servers.

## Development Commands

### Docker Environment
```bash
# Start all services (API + SFTP server)
./start.sh

# Alternative Docker commands
docker-compose up -d
docker-compose down
docker-compose logs -f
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

### Service Endpoints
- API Service: http://localhost:8000
- SFTP Server: localhost:2222 (user: tdcc, password: tdcc123)
- Health Check: http://localhost:8000/health

## Architecture Overview

### Core Components

1. **Handler Factory Pattern** (`app/core/handler_factory.py`)
   - Centralized registry for all business function handlers
   - Maps function codes (e.g., "165F_FTP") to handler classes
   - Currently supports 12 different TDCC function codes

2. **Business Function Handlers** (`app/handlers/`)
   - Each handler inherits from `BaseHandler` 
   - Handles specific TDCC business functions (FPC165, FPC167, etc.)
   - Responsible for XML processing, file generation, and SFTP upload

3. **Template-Based XML Processing** (`app/services/xml_template_manager.py`)
   - YAML-based XML template system with inheritance
   - Common field definitions in `config/xml_templates/common_fields.yaml`
   - Function-specific templates in `config/xml_templates/fpc{code}_template.yaml`
   - Supports field mapping, validation, and default values

4. **SFTP Integration** (`app/services/sftp_service.py`)
   - Handles file uploads to remote SFTP servers
   - Configured via environment variables or docker-compose settings

5. **SOAP/REST Dual Interface**
   - REST endpoints: `/process-xml`, `/process-xml-text`
   - SOAP endpoints: `/`, `/BlueStarService` (compatible with TDCC standards)

### Data Flow

1. **Request Reception**: XML messages received via SOAP or REST
2. **XML Parsing**: Extract `autoftpfun` business function code
3. **Handler Selection**: Factory pattern selects appropriate handler
4. **Template Processing**: XML content parsed using YAML templates
5. **File Generation**: Handler generates response files based on business logic
6. **SFTP Upload**: Generated files uploaded to configured SFTP server
7. **Response**: SOAP/REST response sent back to client

### Configuration Structure

- **Settings**: `config/settings.py` - Pydantic-based configuration
- **XML Templates**: `config/xml_templates/` - YAML-based template definitions
- **Resource Files**: `resources/dynamic/` and `resources/static/` - Sample data files

### Key Services

- **Daily Upload Service**: Scheduled task (3:00 AM) for batch file uploads
- **XML Parser Service**: Handles XML content parsing and validation  
- **Upload XML Parser Service**: Dedicated parser for Upload functionality
- **SOAP Service**: Processes SOAP envelope and generates compliant responses
- **File Matcher**: Matches and processes files based on naming patterns

## Handler Development

### Creating New Handlers

1. Create handler class in `app/handlers/` inheriting from `BaseHandler`
2. Implement required methods: `process_request()`, `generate_response_file()`
3. Register in `HandlerFactory._handlers` dictionary
4. Create corresponding YAML template in `config/xml_templates/`

### Template Configuration

Templates support inheritance from `common_fields.yaml` and include:
- Field mappings from XML tags to standard field names
- Required field validation rules
- Default values and overrides
- Response message templates

## Testing and Sample Data

The `resources/` directory contains sample TDCC files organized by:
- `dynamic/`: Files that change frequently
- `static/`: Reference/lookup files

File naming follows TDCC convention: `1480_{function_code}_{date}_{sequence}_{subcategory}_999999.txt`

## Adding New FPC Function Codes

Complete steps for adding a new FPC function code:

### 1. Create and Check XML Template Configuration (Priority Item)

Create `fpcXXX_template.yaml` in `config/xml_templates/` and check required fields:

**Step 1a: Check `config/xml_templates/common_fields.yaml`**
- Verify all required fields for the new function are defined in `field_definitions.common`
- If new fields are missing, add them to `common_fields.yaml` first

**Step 1b: Create Function-Specific Template**
```yaml
extends: "./common_fields.yaml"

fields_config:
  required_fields:
    - "autoftpfun"
    - "TxCod"
    - "BrkCod"
    # Add function-specific required fields

  default_overrides:
    # Function-specific default value overrides

response_generation:
  messages:
    success:
      # Success messages for various scenarios
    error: "處理失敗: {error_message}"
  
  file_naming:
    options_included: ["stock_no", "option1", "option2"]
    options_when_all_stocks: ["option1", "option2"]

format_config_reference:
  format_mapping:
    # option1 value to format name mapping
```

### 2. Add XML Model Definition

Add new request model in `app/models/xml_models.py`:

```python
class FPCXXXRequest(BaseFPCRequest):
    # Define specific fields based on function requirements
    # Field names must correspond to definitions in common_fields.yaml
    field_name: str = Field(default="default_value", description="Field description")
```

### 3. Update XML Parser

Add function support in `app/services/xml_parser.py`:

**Step 3a: Update Imports**
```python
from app.models.xml_models import (
    # Existing imports...
    FPCXXXRequest,  # New addition
)
```

**Step 3b: Add Parsing Logic**
```python
# Add to parse_xml method conditional checks
if autoftpfun == "XXXF_FTP":
    result = self._parse_fpcXXX(root, header)
    return result.__dict__

# Add dedicated parsing method
def _parse_fpcXXX(self, root, header: BlueStarHeader) -> FPCXXXRequest:
    return FPCXXXRequest(
        header=header,
        autoftpfun=self._get_text(root, "autoftpfun") or "XXXF_FTP",
        tx_cod=self._get_text(root, "TxCod") or "XXX",
        brk_cod=self._get_text(root, "BrkCod") or "",
        # Other fields based on model definition
    )
```

### 4. Create Handler Class

Create `fpcXXX_handler.py` in `app/handlers/`:

```python
from app.handlers.base_handler import BaseHandler
from app.models.xml_models import APIResponse

class FPCXXXHandler(BaseHandler):
    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        # Implement specific business logic
        pass
    
    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        # Generate response file
        pass
```

### 5. Register Handler to Factory

In `app/core/handler_factory.py`:

**Step 5a: Add Import**
```python
from app.handlers.fpcXXX_handler import FPCXXXHandler
```

**Step 5b: Register Mapping**
```python
class HandlerFactory:
    _handlers: Dict[str, Type[BaseHandler]] = {
        # Existing handlers...
        "XXXF_FTP": FPCXXXHandler,  # Add this line
    }
```

### 6. (Optional) Create Dedicated Formatter

If special file format is needed, create corresponding formatter in `app/formats/`.

### 7. Add Test Resource Files

Add test sample files in `resources/dynamic/` or `resources/static/`:
`1480_XXX_YYYYMMDD_{sequence}_{subcategory}_999999.txt`

### Important Notes

1. **Field Consistency**: Ensure field names are identical across `common_fields.yaml`, `xml_models.py`, and `xml_parser.py`
2. **Template Inheritance**: New templates must use `extends: "./common_fields.yaml"` to inherit common field definitions
3. **Validation Testing**: Verify new function registration via `/supported-functions` endpoint
4. **Naming Convention**: Function code format is `{number}F_FTP`, handler class naming is `FPC{number}Handler`

## Upload Functionality (要求檔案)

The system now supports two types of functionality:

### Download Functions (取得檔案) - Original Functionality
- **Purpose**: Retrieve files from TDCC
- **Function Code Format**: `{number}F_FTP` (e.g., "165F_FTP")
- **Handler Naming**: `FPC{number}Handler`
- **Response**: Generates files and uploads to SFTP
- **Location**: `app/handlers/` (root level)

### Upload Functions (要求檔案) - New Functionality  
- **Purpose**: Submit/upload data to TDCC
- **Function Code Format**: `{number}` (e.g., "140")
- **Handler Naming**: `STP{number}Handler`
- **Response**: Standard XML success/failure messages
- **Location**: `app/handlers/upload/`

### Upload Architecture Components

1. **Upload Common Fields**: `config/xml_templates/upload/upload_common_fields.yaml`
   - Dedicated field definitions for Upload functionality
   - Standard response message templates
   - Validation rules and conditional logic

2. **Base Upload Handler**: `app/handlers/upload/base_upload_handler.py`
   - Provides standard XML response generation
   - Common validation methods
   - Error handling framework

3. **Upload XML Parser**: `app/services/upload_xml_parser.py`
   - Specialized parser for Upload XML messages
   - Supports direct function code format (not xxxF_FTP)

4. **Upload Models**: Extended `app/models/xml_models.py`
   - `BlueStarUploadHeader`: Upload-specific header model
   - `BaseUploadRequest`: Base model for Upload requests
   - Function-specific request models (e.g., `STP140Request`)

### Upload API Endpoints

- **POST /process-upload-xml**: Upload XML file processing
- **POST /process-upload-xml-text**: Direct XML text processing
- **GET /supported-functions**: Returns both download and upload functions

### Adding New Upload Functions

Follow similar steps as Download functions but use Upload-specific components:

1. Create YAML template in `config/xml_templates/upload/`
2. Add request model in `app/models/xml_models.py` 
3. Create handler in `app/handlers/upload/` inheriting from `BaseUploadHandler`
4. Register handler using `HandlerFactory.register_upload_handler()`
5. Add parsing logic to `upload_xml_parser.py`

### Upload Function Example: STP140

STP140 demonstrates a complete Upload function implementation:
- **Purpose**: Account opening data submission (開戶基本資料建檔)
- **Validation**: Required fields, format validation, conditional validation
- **Processing**: Data logging and business logic processing
- **Response**: Standard XML success/failure format

## Environment Variables

Key configuration via environment variables (see `config/settings.py`):
- `SFTP_HOST`, `SFTP_PORT`, `SFTP_USER`, `SFTP_PASS`: SFTP connection settings
- `API_HOST`, `API_PORT`, `API_DEBUG`: API server configuration

## Logging

Structured logging with loguru:
- Console output at INFO level
- File logging at DEBUG level with 30-day retention
- Logs stored in `logs/app.log`