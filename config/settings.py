from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    api_debug: bool = True

    # SFTP Configuration
    sftp_host: str = "sftp-server"
    sftp_port: int = 22
    sftp_user: str = "tdcc"
    sftp_pass: str = "123456789888"
    sftp_base_path: str = ""

    # File Processing
    max_file_size: int = 10485760  # 10MB
    allowed_extensions: str = ".xml,.txt"

    # ZIP Encryption Configuration
    enable_zip_encryption: str = "Y"  # Y=Enable encryption, N=No encryption
    zip_password: str = "987654321111"  # ZIP encryption password (for testing)

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()