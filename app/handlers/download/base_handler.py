import os
import threading
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional

from loguru import logger

from app.core.download_response_handler import DownloadResponseHandler
from app.core.tdcc_error_handler import TDCCError
from app.models.base_xml_model import APIResponse
from app.services.sftp_service import SFTPService


class BaseHandler(ABC):
    def __init__(self):
        self.sftp_service = SFTPService()
        self.download_response_handler = DownloadResponseHandler()

    @abstractmethod
    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        pass

    @abstractmethod
    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        pass

    def handle_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            logger.info(f"開始處理請求: {request_data.get('autoftpfun', 'Unknown')}")
            
            # 檢查是否有欄位驗證錯誤
            if "field_validation_error" in request_data:
                logger.warning("發現欄位驗證錯誤，產生錯誤檔案")

                validation_error = request_data["field_validation_error"]

                # 如果是TDCCError物件，使用新的錯誤處理
                if isinstance(validation_error, TDCCError):
                    return self.handle_typed_error(validation_error, request_data)

                # 舊格式的字串錯誤，保持向後兼容
                if isinstance(validation_error, str):
                    if validation_error.startswith("<?xml"):
                        # 從完整的 SOAP 回應中提取錯誤訊息
                        import re
                        error_msg_match = re.search(r'<ERRORMSG>(.*?)</ERRORMSG>', validation_error, re.DOTALL)
                        error_message = error_msg_match.group(1).strip() if error_msg_match else "欄位驗證失敗"
                    else:
                        error_message = validation_error

                    function_code = request_data.get('autoftpfun', 'UNKNOWN')
                    return self.handle_error(error_message, function_code, request_data)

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

    def handle_success(self, file_path: str, message: str = "") -> APIResponse:
        """統一處理成功情況"""
        if not message:
            filename = os.path.basename(file_path)
            message = self.download_response_handler.generate_success_response(filename)
        
        return APIResponse(
            success=True,
            message=message,
            file_path=file_path
        )
    
    def handle_typed_error(self, error: TDCCError, request_data: Dict[str, Any] = None) -> APIResponse:
        """處理分類的TDCC錯誤 - 新的統一錯誤處理"""
        try:
            # 生成對應的錯誤XML
            error_xml = error.to_response_xml()

            # 產生錯誤檔案 (傳遞請求資料)
            error_file_path = self.download_response_handler.generate_error_xml_file_from_xml(
                error_xml, error.function_code, request_data
            )

            if error_file_path:
                # 延遲上傳錯誤檔案 (保持TDCC模擬)
                threading.Thread(
                    target=self._delayed_sftp_upload,
                    args=(request_data or {}, error_file_path),  # 使用實際的request_data
                    daemon=True
                ).start()

                filename = os.path.basename(error_file_path)
                success_message = self.download_response_handler.generate_success_response(filename)

                return APIResponse(
                    success=True,  # 即使是錯誤，也要回傳 success=True 因為已產生檔案
                    message=success_message + f" 錯誤檔案將在2秒後上傳至SFTP",
                    file_path=error_file_path
                )

            # 如果無法產生錯誤檔案，回傳失敗
            return APIResponse(
                success=False,
                message=f"錯誤處理失敗: {error.message}"
            )

        except Exception as e:
            logger.error(f"錯誤處理失敗: {str(e)}")
            return APIResponse(
                success=False,
                message=f"錯誤處理失敗: {error.message}"
            )

    def handle_error(self, error_message: str, function_code: str, request_data: Dict[str, Any]) -> APIResponse:
        """向後兼容的錯誤處理方法"""
        logger.warning("使用舊版錯誤處理方法，建議更新到 handle_typed_error")

        # 產生錯誤 XML 檔案
        error_file_path = self.download_response_handler.generate_error_xml_file(
            error_message, function_code, request_data
        )

        if error_file_path:
            # 上傳錯誤檔案並回傳成功訊息格式
            upload_success = self.download_response_handler.upload_file_to_sftp(error_file_path)
            filename = os.path.basename(error_file_path)

            if upload_success:
                success_message = self.download_response_handler.generate_success_response(filename)
                return APIResponse(
                    success=True,  # 注意：即使是錯誤，也要回傳 success=True 因為已產生檔案
                    message=success_message,
                    file_path=error_file_path
                )

        # 如果無法產生錯誤檔案，回傳失敗
        return APIResponse(
            success=False,
            message=f"處理失敗: {error_message}"
        )
