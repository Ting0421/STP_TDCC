from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STP152Request


class STP152Handler(BaseUploadHandler):
    """STP152 證券圈存申請處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "152"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP152請求資料"""
        try:
            # 建立STP152請求模型進行基本驗證
            stp152_request = STP152Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stp152_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def _validate_business_logic(self, request: STP152Request) -> tuple[bool, str]:
        """驗證STP152業務邏輯"""
        # 驗證Type欄位（必須是指定的值）
        valid_types = ["0", "1", "A", "B", "C"]
        if request.type not in valid_types:
            return False, f"交易類別必須是{', '.join(valid_types)}其中之一，目前值: {request.type}"

        return True, ""

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP152上傳邏輯"""
        try:
            stp152_request = STP152Request(**request_data)

            # 處理證券圈存申請邏輯
            processing_result = self._process_earmarking_request(stp152_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message()

            type_name = self._get_type_name(stp152_request.type)
            logger.info(
                f"STP152處理成功 - 帳號: {stp152_request.account_no}, 證券代號: {stp152_request.stock_no}, 類別: {type_name}"
            )

            return True, success_message

        except Exception as e:
            logger.error(f"STP152處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _process_earmarking_request(self, request: STP152Request) -> tuple[bool, str]:
        """處理證券圈存申請邏輯"""
        try:
            # 記錄圈存申請
            type_name = self._get_type_name(request.type)
            logger.info(
                f"開始處理證券圈存申請 - 帳號: {request.account_no}, 證券代號: {request.stock_no}, 類別: {type_name}"
            )

            # 根據文件，所有欄位只進行讀取，只對Type進行驗證
            self._log_processed_data(request, type_name)

            logger.info(f"證券圈存申請處理完成 - 帳號: {request.account_no}, 證券代號: {request.stock_no}")

            return True, "證券圈存申請處理成功"

        except Exception as e:
            logger.error(f"證券圈存申請處理失敗: {str(e)}")
            return False, f"證券圈存申請處理失敗: {str(e)}"

    def _get_type_name(self, type_code: str) -> str:
        """取得交易類別名稱"""
        type_names = {
            "0": "集中/櫃檯/鉅額普通賣出預收交易(T+2日交割)",
            "1": "集中/櫃檯/鉅額借券賣出預收交易(T+2日交割)",
            "A": "證金標借",
            "B": "證金議借",
            "C": "證金/天然災害標購(T日交割)",
        }
        return type_names.get(type_code, f"未知交易類別({type_code})")

    def _get_success_message(self) -> str:
        """取得成功訊息，匹配模板中定義的訊息"""
        return "證券圈存申請處理成功"

    def _log_processed_data(self, request: STP152Request, type_name: str) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STP152 證券圈存申請 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"帳號: {request.account_no}")
        logger.info(f"證券代號: {request.stock_no}")
        logger.info(f"數額: {request.stk_shr}")
        logger.info(f"交易類別: {type_name} ({request.type})")
        logger.info("=== 圈存申請處理完成 ===")
