from typing import Any, Dict, Optional

from loguru import logger
from pydantic import ValidationError

from app.core.tdcc_error_handler import TDCCError, TDCCErrorHandler
from app.handlers.download.base_handler import BaseHandler
from app.models.base_xml_model import APIResponse
from app.models.download_xml_model import FPC374Request
from app.services.file_matcher import FileMatcherService


class FPC374Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        self.file_matcher = FileMatcherService()
        self.function_code = "374F_FTP"

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 1. 驗證FPC374特定的參數
            validation_error = self._validate_fpc374_options(request_data)
            if validation_error:
                return self.handle_typed_error(validation_error)

            # 2. 解析為強類型模型
            fpc374_request = FPC374Request(**request_data)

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
            logger.error(f"FPC374處理失敗: {str(e)}")
            error = TDCCErrorHandler.handle_system_error(
                f"FPC374處理失敗: {str(e)}", self.function_code, request_data.get("rq_uid")
            )
            return self.handle_typed_error(error)

    def _validate_fpc374_options(self, request_data: Dict[str, Any]) -> Optional[TDCCError]:
        """驗證FPC374特定的option1和take_borrow_date參數"""
        rq_uid = request_data.get("rq_uid")

        # 驗證option1 (查詢類型)
        option1 = request_data.get("option1")
        if option1 and option1 not in ["1", "2", "5", "6"]:
            return TDCCErrorHandler.handle_field_validation(
                "option1", f"Invalid value: {option1}, expected 1, 2, 5, or 6", self.function_code, rq_uid
            )

        # 驗證take_borrow_date格式
        take_borrow_date = request_data.get("take_borrow_date", "0000000")
        if not self._validate_take_borrow_date(take_borrow_date):
            return TDCCErrorHandler.handle_field_validation(
                "take_borrow_date",
                f"Invalid format: {take_borrow_date}, expected 7-digit number",
                self.function_code,
                rq_uid,
            )

        return None

    def _get_query_type_name(self, option1: str) -> str:
        """根據Option1取得查詢類型名稱"""
        type_mapping = {"1": "借券查詢(預設)", "2": "借出查詢", "5": "借貸證券借出查詢", "6": "借貸證券借入查詢"}
        return type_mapping.get(option1, f"未知類型({option1})")

    def _get_format_name(self, option1: str) -> str:
        """根據Option1取得格式名稱"""
        format_mapping = {
            "1": "borrow_inquiry",  # 借券查詢
            "2": "lend_inquiry",  # 借出查詢
            "5": "securities_lend",  # 借貸證券借出查詢
            "6": "securities_borrow",  # 借貸證券借入查詢
        }
        return format_mapping.get(option1, "borrow_inquiry")

    def _validate_take_borrow_date(self, take_borrow_date: str) -> bool:
        """驗證取借日格式 (7位數字)"""
        if take_borrow_date == "0000000":
            return True  # 空白表示不限制

        # 驗證日期格式 (7位數字)
        if len(take_borrow_date) != 7:
            return False

        try:
            # 只驗證是否為數字
            int(take_borrow_date)
            return True
        except ValueError:
            return False

    def _format_take_borrow_date_display(self, take_borrow_date: str) -> str:
        """格式化取借日顯示"""
        if take_borrow_date == "0000000":
            return "不限制"

        if self._validate_take_borrow_date(take_borrow_date):
            return take_borrow_date  # 直接顯示7位數字
        else:
            return take_borrow_date

    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        """
        使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案並重新命名
        """
        try:
            logger.info("開始使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案")

            # 使用檔案匹配服務處理整個流程
            zip_file_path = self.file_matcher.process_file_request(request_data)

            if zip_file_path:
                logger.info(f"FPC374回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("檔案處理失敗")
                return None

        except Exception as e:
            logger.error(f"FPC374檔案生成失敗: {str(e)}")
            return None
