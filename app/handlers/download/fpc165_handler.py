import os
from typing import Any, Dict, Optional

from loguru import logger

from app.handlers.download.base_handler import BaseHandler
from app.models.base_xml_model import APIResponse
from app.models.download_xml_model import FPC165Request
from app.services.file_matcher import FileMatcherService
from app.utils.tdcc_naming import TDCCNamingUtils
from app.utils.timezone import get_current_time


class FPC165Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        self.file_matcher = FileMatcherService()

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 解析FPC165請求
            fpc165_request = FPC165Request(**request_data)

            # 生成回應檔案
            response_file = self.generate_response_file(request_data)
            
            if response_file:
                # 成功生成檔案
                return self.handle_success(response_file)
            else:
                # 檔案生成失敗
                return self.handle_error("檔案生成失敗", "165F_FTP", request_data)

        except Exception as e:
            logger.error(f"FPC165處理失敗: {str(e)}")
            return self.handle_error(f"FPC165處理失敗: {str(e)}", "165F_FTP", request_data)

    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        """
        使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案並重新命名
        """
        try:
            logger.info("開始使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案")

            # 使用檔案匹配服務處理整個流程
            zip_file_path = self.file_matcher.process_file_request(request_data)

            if zip_file_path:
                logger.info(f"FPC165回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("檔案處理失敗")
                return None

        except Exception as e:
            logger.error(f"FPC165檔案生成失敗: {str(e)}")
            return None

