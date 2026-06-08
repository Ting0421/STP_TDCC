from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_debug: bool = True

    # SFTP Configuration (single source: docker-compose.yml SFTP_USER / SFTP_PASS)
    sftp_host: str = "sftp-server"
    sftp_port: int = 22
    sftp_user: str = "tdcc"
    sftp_pass: str = "tdcc123"
    sftp_base_path: str = ""

    # SOAP/HTTP Basic-Auth (single source: docker-compose.yml SOAP_USER / SOAP_PASS)
    soap_user: str = "tdcc"
    soap_pass: str = "tdcc123"

    # File Processing
    max_file_size: int = 10485760  # 10MB
    allowed_extensions: str = ".xml,.txt"

    # ZIP Encryption Configuration (single source: docker-compose.yml ZIP_PASSWORD)
    enable_zip_encryption: str = "Y"  # Y=Enable encryption, N=No encryption
    zip_password: str = "1234567891234"  # ZIP encryption password (overridden by ZIP_PASSWORD env)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()