from typing import Any, Dict, Optional

from loguru import logger
from pydantic import ValidationError

from app.core.tdcc_error_handler import TDCCError, TDCCErrorHandler
from app.handlers.download.base_handler import BaseHandler
from app.models.base_xml_model import APIResponse
from app.models.download_xml_model import FPCK17Request
from app.services.file_matcher import FileMatcherService


class FPCK17Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        self.file_matcher = FileMatcherService()
        self.function_code = "K17F_FTP"

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 1. 驗證FPCK17特定的參數
            validation_error = self._validate_fpck17_options(request_data)
            if validation_error:
                return self.handle_typed_error(validation_error)

            # 2. 解析為強類型模型
            fpck17_request = FPCK17Request(**request_data)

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
            logger.error(f"FPCK17處理失敗: {str(e)}")
            error = TDCCErrorHandler.handle_system_error(
                f"FPCK17處理失敗: {str(e)}", self.function_code, request_data.get("rq_uid")
            )
            return self.handle_typed_error(error)

    def _validate_fpck17_options(self, request_data: Dict[str, Any]) -> Optional[TDCCError]:
        """驗證FPCK17特定的inq_type和option1參數"""
        rq_uid = request_data.get("rq_uid")

        # 驗證inq_type (查詢類別)
        inq_type = request_data.get("inq_type")
        if inq_type and inq_type not in ["1", "2"]:
            return TDCCErrorHandler.handle_field_validation(
                "inq_type", f"Invalid value: {inq_type}, expected 1 or 2", self.function_code, rq_uid
            )

        # 驗證option1 (確認類別)
        option1 = request_data.get("option1")
        if option1 and option1 not in ["0", "1", "2", "3", "4"]:
            return TDCCErrorHandler.handle_field_validation(
                "option1", f"Invalid value: {option1}, expected 0, 1, 2, 3, or 4", self.function_code, rq_uid
            )

        return None

    def _get_query_type_name(self, inq_type: str) -> str:
        """根據InqType取得查詢類別名稱"""
        type_mapping = {"1": "保管機構", "2": "證券商"}
        return type_mapping.get(inq_type, f"未知查詢類別({inq_type})")

    def _get_confirm_type_name(self, option1: str) -> str:
        """根據Option1取得確認類別名稱"""
        type_mapping = {"0": "全部", "1": "已完成", "2": "未完成", "3": "未預撥", "4": "未通知"}
        return type_mapping.get(option1, f"未知確認類別({option1})")

    def _get_format_name(self, inq_type: str, option1: str) -> str:
        """根據InqType和Option1取得格式名稱"""
        # 使用組合方式命名格式
        inq_type_map = {"1": "custodian", "2": "broker"}  # 保管機構  # 證券商
        option1_map = {
            "0": "all",  # 全部
            "1": "completed",  # 已完成
            "2": "incomplete",  # 未完成
            "3": "not_advance",  # 未預撥
            "4": "not_notify",  # 未通知
        }

        format_prefix = inq_type_map.get(inq_type, "custodian")
        format_suffix = option1_map.get(option1, "all")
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
                logger.info(f"FPCK17回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("檔案處理失敗")
                return None

        except Exception as e:
            logger.error(f"FPCK17檔案生成失敗: {str(e)}")
            return None
