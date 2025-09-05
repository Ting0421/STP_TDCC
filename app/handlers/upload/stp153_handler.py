from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STP153Request


class STP153Handler(BaseUploadHandler):
    """STP153 證券解圈處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "153"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP153請求資料"""
        try:
            # 建立STP153請求模型進行基本驗證
            stp153_request = STP153Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stp153_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP153上傳邏輯"""
        try:
            stp153_request = STP153Request(**request_data)

            # 處理證券解圈邏輯
            processing_result = self._process_stock_unlock(stp153_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message()

            logger.info(f"STP153處理成功 - 帳號: {stp153_request.account_no}, 證券: {stp153_request.stock_no}")

            return True, success_message

        except Exception as e:
            logger.error(f"STP153處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _validate_business_logic(self, request: STP153Request) -> tuple[bool, str]:
        """驗證STP153業務邏輯"""
        # 驗證交易類別
        valid_types = ["0", "1", "4", "A", "B", "C"]
        if request.type not in valid_types:
            return False, f"交易類別必須是 {valid_types} 之一，目前值: {request.type}"

        # 驗證證券代號格式 (4-6位數字或英文字母)
        if not request.stock_no or len(request.stock_no) < 4 or len(request.stock_no) > 6:
            return False, f"證券代號必須是4-6位數字或英文字母，目前值: {request.stock_no}"

        # 驗證數額格式 (整數13位以內)
        if not request.stk_shr.isdigit() or len(request.stk_shr) > 13:
            return False, f"數額必須是13位以內的整數，目前值: {request.stk_shr}"

        # 驗證數額不能為0
        if int(request.stk_shr) <= 0:
            return False, f"數額必須大於0，目前值: {request.stk_shr}"

        return True, ""

    def _process_stock_unlock(self, request: STP153Request) -> tuple[bool, str]:
        """處理證券解圈邏輯"""
        try:
            logger.info(f"開始處理證券解圈 - 帳號: {request.account_no}, 證券: {request.stock_no}")

            # 根據文件，所有欄位只進行讀取，只對Type進行驗證
            self._log_processed_data(request)

            # 根據交易類別記錄不同的處理狀態
            type_descriptions = {
                "0": "集中/櫃檯/鉅額普通賣出預收交易(T+2 日交割)",
                "1": "集中/櫃檯/鉅額借券賣出預收交易(T+2 日交割)",
                "4": "借券控管",
                "A": "證金標借",
                "B": "證金議借",
                "C": "證金/天然災害標購(T 日交割)"
            }

            type_desc = type_descriptions.get(request.type, "未知交易類別")
            logger.info(f"交易類別 {request.type}: {type_desc}")

            logger.info(f"證券解圈處理完成 - 帳號: {request.account_no}")

            return True, "證券解圈處理成功"

        except Exception as e:
            logger.error(f"證券解圈處理失敗: {str(e)}")
            return False, f"證券解圈處理失敗: {str(e)}"

    def _get_success_message(self) -> str:
        """取得成功訊息，匹配模板中定義的訊息"""
        return "證券解圈處理成功"

    def _log_processed_data(self, request: STP153Request) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STP153 證券解圈 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"帳號: {request.account_no}")
        logger.info(f"帳號長度: {request.account_no_len}")
        logger.info(f"證券代號: {request.stock_no}")
        logger.info(f"證券代號長度: {request.stock_no_len}")
        logger.info(f"數額: {request.stk_shr}")
        logger.info(f"數額長度: {request.stk_shr_len}")
        logger.info(f"交易類別: {request.type}")
        logger.info(f"交易類別長度: {request.type_len}")
        logger.info("=== 資料處理完成 ===")