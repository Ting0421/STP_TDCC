import os
from typing import Any, Dict, Optional

from loguru import logger
from pydantic import ValidationError

from app.handlers.download.base_handler import BaseHandler
from app.models.base_xml_model import APIResponse
from app.models.download_xml_model import FPC165Request
from app.services.file_matcher import FileMatcherService
from app.core.tdcc_error_handler import TDCCErrorHandler, TDCCError
from app.utils.tdcc_naming import TDCCNamingUtils
from app.utils.timezone import get_current_time


class FPC165Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        self.file_matcher = FileMatcherService()
        self.function_code = "165F_FTP"

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 1. 驗證FPC165特定的option參數
            validation_error = self._validate_fpc165_options(request_data)
            if validation_error:
                return self.handle_typed_error(validation_error)

            # 2. 解析為強類型模型
            fpc165_request = FPC165Request(**request_data)

            # 3. 生成回應檔案 (保持延遲上傳邏輯)
            response_file = self.generate_response_file(request_data)

            if response_file:
                return self.handle_success(response_file)
            else:
                # 檔案生成失敗 → 系統錯誤
                error = TDCCErrorHandler.handle_system_error(
                    "檔案生成失敗", self.function_code, request_data.get("rq_uid")
                )
                return self.handle_typed_error(error)

        except ValidationError as e:
            # Pydantic驗證錯誤 → 欄位驗證失敗
            error = TDCCErrorHandler.handle_field_validation(
                "request_validation", str(e), self.function_code, request_data.get("rq_uid")
            )
            return self.handle_typed_error(error)
        except Exception as e:
            # 其他錯誤 → 系統錯誤
            logger.error(f"FPC165處理失敗: {str(e)}")
            error = TDCCErrorHandler.handle_system_error(
                f"FPC165處理失敗: {str(e)}", self.function_code, request_data.get("rq_uid")
            )
            return self.handle_typed_error(error)

    def _validate_fpc165_options(self, request_data: Dict[str, Any]) -> Optional[TDCCError]:
        """驗證FPC165特定的option1/option2參數"""
        rq_uid = request_data.get("rq_uid")

        # 驗證option1 (查詢類別)
        option1 = request_data.get("option1")
        if option1 and option1 not in ["0", "1"]:
            return TDCCErrorHandler.handle_field_validation(
                "option1", f"Invalid value: {option1}, expected 0 or 1", self.function_code, rq_uid
            )

        # 驗證option2 (證券類型)
        option2 = request_data.get("option2")
        if option2 and option2 not in ["0", "1"]:
            return TDCCErrorHandler.handle_field_validation(
                "option2", f"Invalid value: {option2}, expected 0 or 1", self.function_code, rq_uid
            )

        return None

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

