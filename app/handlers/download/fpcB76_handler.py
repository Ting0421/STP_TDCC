from typing import Any, Dict, Optional

from loguru import logger
from pydantic import ValidationError

from app.core.tdcc_error_handler import TDCCError, TDCCErrorHandler
from app.handlers.download.base_handler import BaseHandler
from app.models.base_xml_model import APIResponse
from app.models.download_xml_model import FPCB76Request
from app.services.file_matcher import FileMatcherService


class FPCB76Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        self.file_matcher = FileMatcherService()
        self.function_code = "B76F_FTP"

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 1. 驗證FPCB76特定的買賣別/交易類別/市場別參數
            validation_error = self._validate_fpcb76_options(request_data)
            if validation_error:
                return self.handle_typed_error(validation_error)

            # 2. 解析為強類型模型
            fpcb76_request = FPCB76Request(**request_data)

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
            logger.error(f"FPCB76處理失敗: {str(e)}")
            error = TDCCErrorHandler.handle_system_error(
                f"FPCB76處理失敗: {str(e)}", self.function_code, request_data.get("rq_uid")
            )
            return self.handle_typed_error(error)

    def _validate_fpcb76_options(self, request_data: Dict[str, Any]) -> Optional[TDCCError]:
        """驗證FPCB76的買賣別(trade_type)、交易類別(option1)、市場別(option2)參數"""
        rq_uid = request_data.get("rq_uid")

        # 驗證trade_type (買賣別)
        trade_type = request_data.get("trade_type")
        if trade_type and trade_type not in ["0", "1", "2"]:
            return TDCCErrorHandler.handle_field_validation(
                "trade_type", f"Invalid value: {trade_type}, expected 0, 1 or 2", self.function_code, rq_uid
            )

        # 驗證option1 (交易類別)
        option1 = request_data.get("option1")
        if option1 and option1 not in ["1", "2", "3"]:
            return TDCCErrorHandler.handle_field_validation(
                "option1", f"Invalid value: {option1}, expected 1, 2 or 3", self.function_code, rq_uid
            )

        # 驗證option2 (市場別)
        option2 = request_data.get("option2")
        if option2 and option2 not in ["0", "1"]:
            return TDCCErrorHandler.handle_field_validation(
                "option2", f"Invalid value: {option2}, expected 0 or 1", self.function_code, rq_uid
            )

        return None

    def _get_trade_type_name(self, trade_type: str) -> str:
        """根據買賣別取得名稱"""
        type_mapping = {"0": "買", "1": "賣", "2": "全部"}
        return type_mapping.get(trade_type, f"未知買賣別({trade_type})")

    def _get_option1_name(self, option1: str) -> str:
        """根據Option1取得交易類別名稱"""
        type_mapping = {"1": "鉅額", "2": "拍賣/一般標購", "3": "證金/天然災害標購"}
        return type_mapping.get(option1, f"未知交易類別({option1})")

    def _get_option2_name(self, option2: str) -> str:
        """根據Option2取得市場別名稱"""
        type_mapping = {"0": "集中", "1": "櫃檯"}
        return type_mapping.get(option2, f"未知市場別({option2})")

    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        """
        使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案並重新命名
        """
        try:
            logger.info("開始使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案")

            # 使用檔案匹配服務處理整個流程
            zip_file_path = self.file_matcher.process_file_request(request_data)

            if zip_file_path:
                logger.info(f"FPCB76回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("檔案處理失敗")
                return None

        except Exception as e:
            logger.error(f"FPCB76檔案生成失敗: {str(e)}")
            return None
