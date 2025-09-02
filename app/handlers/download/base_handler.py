import os
import threading
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from loguru import logger

from app.models.base_xml_model import APIResponse
from app.services.sftp_service import SFTPService
from app.utils.tdcc_naming import TDCCNamingUtils


class BaseHandler(ABC):
    def __init__(self):
        self.sftp_service = SFTPService()

    @abstractmethod
    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        pass

    @abstractmethod
    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        pass

    def handle_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            logger.info(f"開始處理請求: {request_data.get('autoftpfun', 'Unknown')}")

            # 處理請求並生成回應檔案
            response = self.process_request(request_data)

            if response.success and response.file_path:
                # 立即返回成功回應，告知檔案已生成
                response.message += " 檔案已生成，將在2秒後上傳至SFTP"
                
                # 啟動背景任務進行延遲上傳
                threading.Thread(
                    target=self._delayed_sftp_upload,
                    args=(request_data, response.file_path),
                    daemon=True
                ).start()

            return response

        except Exception as e:
            logger.error(f"請求處理失敗: {str(e)}")
            return APIResponse(success=False, message=f"處理失敗: {str(e)}")

    def _delayed_sftp_upload(self, request_data: Dict[str, Any], file_path: str):
        """背景任務：延遲2秒後上傳檔案至SFTP"""
        try:
            logger.info(f"背景任務開始：將在2秒後上傳檔案 {file_path}")
            time.sleep(2)  # 延遲2秒
            
            remote_path = self._get_remote_path(request_data, file_path)
            
            if self.sftp_service.upload_file(file_path, remote_path):
                logger.info(f"背景任務成功：檔案已上傳至 {remote_path}")
            else:
                logger.error(f"背景任務失敗：檔案上傳失敗 {remote_path}")
                
        except Exception as e:
            logger.error(f"背景任務SFTP上傳失敗: {str(e)}")

    def _get_remote_path(self, request_data: Dict[str, Any], local_file_path: str) -> str:

        filename = os.path.basename(local_file_path)
        # 直接寫入files目錄，不創建子目錄
        return f"files/{filename}"

    def _get_tdcc_naming_utils(self) -> TDCCNamingUtils:
        """取得TDCC命名工具"""
        return TDCCNamingUtils
