from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from app.models.xml_models import APIResponse
from app.services.sftp_service import SFTPService
from app.utils.tdcc_naming import TDCCNamingUtils
from loguru import logger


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
                # 上傳檔案到SFTP
                remote_path = self._get_remote_path(request_data, response.file_path)
                if self.sftp_service.upload_file(response.file_path, remote_path):
                    response.message += f" 檔案已上傳至: {remote_path}"
                else:
                    response.message += " 但檔案上傳失敗"
            
            return response
            
        except Exception as e:
            logger.error(f"請求處理失敗: {str(e)}")
            return APIResponse(
                success=False,
                message=f"處理失敗: {str(e)}"
            )
    
    def _get_remote_path(self, request_data: Dict[str, Any], local_file_path: str) -> str:
        import os
        filename = os.path.basename(local_file_path)
        # 直接寫入files目錄，不創建子目錄
        return f"files/{filename}"
    
    def _get_tdcc_naming_utils(self) -> TDCCNamingUtils:
        """取得TDCC命名工具"""
        return TDCCNamingUtils