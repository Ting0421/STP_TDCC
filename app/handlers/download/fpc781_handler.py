from typing import Any, Dict, Optional

from loguru import logger
from pydantic import ValidationError

from app.core.tdcc_error_handler import TDCCError, TDCCErrorHandler
from app.handlers.download.base_handler import BaseHandler
from app.models.base_xml_model import APIResponse
from app.models.download_xml_model import FPC781Request
from app.services.file_matcher import FileMatcherService


class FPC781Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        self.file_matcher = FileMatcherService()
        self.function_code = "781F_FTP"

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 1. 驗證FPC781特定的option參數
            validation_error = self._validate_fpc781_options(request_data)
            if validation_error:
                return self.handle_typed_error(validation_error)

            # 2. 解析為強類型模型
            fpc781_request = FPC781Request(**request_data)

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
            logger.error(f"FPC781處理失敗: {str(e)}")
            error = TDCCErrorHandler.handle_system_error(
                f"FPC781處理失敗: {str(e)}", self.function_code, request_data.get("rq_uid")
            )
            return self.handle_typed_error(error)

    def _validate_fpc781_options(self, request_data: Dict[str, Any]) -> Optional[TDCCError]:
        """驗證FPC781特定的option1參數"""
        rq_uid = request_data.get("rq_uid")

        # 驗證option1 (類別類型)
        option1 = request_data.get("option1")
        if option1 and option1 not in ["0", "1", "2"]:
            return TDCCErrorHandler.handle_field_validation(
                "option1", f"Invalid value: {option1}, expected 0, 1, or 2", self.function_code, rq_uid
            )

        return None

    def _get_category_type_name(self, option1: str) -> str:
        """根據Option1取得類別名稱"""
        type_mapping = {"0": "全部", "1": "款項", "2": "證券"}
        return type_mapping.get(option1, f"未知類別({option1})")

    def _get_format_name(self, option1: str) -> str:
        """根據Option1取得格式名稱"""
        format_mapping = {"0": "all_types", "1": "funds_only", "2": "securities_only"}  # 全部  # 款項  # 證券
        return format_mapping.get(option1, "all_types")

    def _get_category_description(self, option1: str) -> str:
        """根據Option1取得類別詳細說明"""
        descriptions = {
            "0": "包含款項和證券的所有圈存解圈異動記錄",
            "1": "僅包含款項圈存解圈異動記錄",
            "2": "僅包含證券圈存解圈異動記錄",
        }
        return descriptions.get(option1, "未知類別")

    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        """
        使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案並重新命名
        """
        try:
            logger.info("開始使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案")

            # 使用檔案匹配服務處理整個流程
            zip_file_path = self.file_matcher.process_file_request(request_data)

            if zip_file_path:
                logger.info(f"FPC781回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("檔案處理失敗")
                return None

        except Exception as e:
            logger.error(f"FPC781檔案生成失敗: {str(e)}")
            return None
