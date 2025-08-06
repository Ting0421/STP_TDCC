import os
from pathlib import Path
from typing import List, Optional

import paramiko
from loguru import logger

from config.settings import settings


class SFTPService:
    def __init__(self):
        self.host = settings.sftp_host
        self.port = settings.sftp_port
        self.username = settings.sftp_user
        self.password = settings.sftp_pass
        self.base_path = settings.sftp_base_path

    def connect(self) -> paramiko.SFTPClient:
        try:
            ssh = paramiko.SSHClient()
            ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            ssh.connect(hostname=self.host, port=self.port, username=self.username, password=self.password)
            sftp = ssh.open_sftp()
            return sftp
        except Exception as e:
            logger.error(f"SFTP連線失敗: {str(e)}")
            raise

    def upload_file(self, local_path: str, remote_path: str) -> bool:
        try:
            sftp = self.connect()

            # 確保遠端目錄存在
            remote_dir = os.path.dirname(remote_path)
            if remote_dir and remote_dir != ".":
                self._ensure_directory_exists(sftp, remote_dir)

            logger.info(f"嘗試上傳檔案: {local_path} -> {remote_path}")
            sftp.put(local_path, remote_path)
            sftp.close()

            logger.info(f"檔案上傳成功: {local_path} -> {remote_path}")
            return True

        except Exception as e:
            logger.error(f"檔案上傳失敗: {str(e)}")
            logger.error(f"本地檔案: {local_path}, 遠端路徑: {remote_path}")
            return False

    def download_file(self, remote_path: str, local_path: str) -> bool:
        try:
            sftp = self.connect()

            # 確保本地目錄存在
            local_dir = os.path.dirname(local_path)
            Path(local_dir).mkdir(parents=True, exist_ok=True)

            sftp.get(remote_path, local_path)
            sftp.close()

            logger.info(f"檔案下載成功: {remote_path} -> {local_path}")
            return True

        except Exception as e:
            logger.error(f"檔案下載失敗: {str(e)}")
            return False

    def list_files(self, remote_dir: str) -> List[str]:
        try:
            sftp = self.connect()
            files = sftp.listdir(remote_dir)
            sftp.close()
            return files
        except Exception as e:
            logger.error(f"列出檔案失敗: {str(e)}")
            return []

    def delete_all_files(self, remote_dir: str) -> bool:
        """
        刪除 SFTP 伺服器上指定目錄下的所有檔案。

        Args:
            remote_dir (str): 要清除檔案的遠端目錄

        Returns:
            bool: 成功則回傳 True，否則 False
        """

        try:
            sftp = self.connect()
            file_list = sftp.listdir(remote_dir)
            for file in file_list:
                remote_file_path = os.path.join(remote_dir, file)
                sftp.remove(remote_file_path)
                logger.info(f"已刪除檔案: {remote_file_path}")
            return True
        except Exception as e:
            logger.error(f"刪除 SFTP 檔案失敗: {str(e)}")
            return False

    def file_exists(self, remote_path: str) -> bool:
        try:
            sftp = self.connect()
            sftp.stat(remote_path)
            sftp.close()
            return True
        except FileNotFoundError:
            return False
        except Exception as e:
            logger.error(f"檢查檔案存在失敗: {str(e)}")
            return False

    def _ensure_directory_exists(self, sftp: paramiko.SFTPClient, directory: str):
        try:
            sftp.stat(directory)
        except FileNotFoundError:
            parent = os.path.dirname(directory)
            if parent != directory:
                self._ensure_directory_exists(sftp, parent)
            sftp.mkdir(directory)
