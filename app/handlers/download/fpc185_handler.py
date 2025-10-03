from typing import Any, Dict, Optional

from loguru import logger
from pydantic import ValidationError

from app.core.tdcc_error_handler import TDCCError, TDCCErrorHandler
from app.handlers.download.base_handler import BaseHandler
from app.models.base_xml_model import APIResponse
from app.models.download_xml_model import FPC185Request
from app.services.file_matcher import FileMatcherService


class FPC185Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        self.file_matcher = FileMatcherService()
        self.function_code = "185F_FTP"

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 1. 驗證FPC185特定的option參數
            validation_error = self._validate_fpc185_options(request_data)
            if validation_error:
                return self.handle_typed_error(validation_error)

            # 2. 解析為強類型模型
            fpc185_request = FPC185Request(**request_data)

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
            logger.error(f"FPC185處理失敗: {str(e)}")
            error = TDCCErrorHandler.handle_system_error(
                f"FPC185處理失敗: {str(e)}", self.function_code, request_data.get("rq_uid")
            )
            return self.handle_typed_error(error)

    def _validate_fpc185_options(self, request_data: Dict[str, Any]) -> Optional[TDCCError]:
        """驗證FPC185特定的option1和option2參數"""
        rq_uid = request_data.get("rq_uid")

        # 驗證option1 (交易類型)
        option1 = request_data.get("option1")
        if option1 and option1 not in ["1", "2", "4"]:
            return TDCCErrorHandler.handle_field_validation(
                "option1", f"Invalid value: {option1}, expected 1, 2, or 4", self.function_code, rq_uid
            )

        # 驗證option2 (市場類型)
        option2 = request_data.get("option2")
        if option2 and option2 not in ["0", "1", "2", "9"]:
            return TDCCErrorHandler.handle_field_validation(
                "option2", f"Invalid value: {option2}, expected 0, 1, 2, or 9", self.function_code, rq_uid
            )

        return None

    def _get_transaction_type_name(self, option1: str) -> str:
        """根據Option1取得交易類型名稱"""
        type_mapping = {"1": "一般-新台幣", "2": "一般-外幣", "4": "證金/天然災害標購"}
        return type_mapping.get(option1, f"未知類型({option1})")

    def _get_market_type_name(self, option2: str) -> str:
        """根據Option2取得市場類型名稱"""
        type_mapping = {"0": "集中", "1": "櫃檯", "2": "興櫃", "9": "集中+櫃檯"}
        return type_mapping.get(option2, f"未知市場({option2})")

    def _get_format_name(self, option1: str, option2: str) -> str:
        """根據Option1和Option2取得格式名稱"""
        # 使用組合方式命名格式
        option1_map = {"1": "twd", "2": "foreign", "4": "special"}  # 新台幣  # 外幣  # 證金/天然災害
        option2_map = {"0": "listed", "1": "otc", "2": "emerging", "9": "combined"}  # 集中  # 櫃檯  # 興櫃  # 集中+櫃檯

        format_prefix = option1_map.get(option1, "twd")
        format_suffix = option2_map.get(option2, "listed")
        return f"{format_prefix}_{format_suffix}"

    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        """
        使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案並重新命名
        """
        try:
            logger.info("開始使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案")

            # 使用檔案匹配服務處理整個流程
            zip_file_path = self.file_matcher.process_file_request(request_data)

            if zip_file_path:
                logger.info(f"FPC185回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("檔案處理失敗")
                return None

        except Exception as e:
            logger.error(f"FPC185檔案生成失敗: {str(e)}")
            return None
