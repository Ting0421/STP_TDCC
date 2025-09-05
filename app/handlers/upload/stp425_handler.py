from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STP425Request


class STP425Handler(BaseUploadHandler):
    """STP425 借入餘額匯撥處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "425"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP425請求資料"""
        try:
            # 建立STP425請求模型進行基本驗證
            stp425_request = STP425Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stp425_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP425上傳邏輯"""
        try:
            stp425_request = STP425Request(**request_data)

            # 處理借入餘額匯撥邏輯
            processing_result = self._process_balance_transfer(stp425_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message()

            logger.info(f"STP425處理成功 - 匯出帳號: {stp425_request.out_account_no}, 匯入帳號: {stp425_request.in_account_no}")

            return True, success_message

        except Exception as e:
            logger.error(f"STP425處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _validate_business_logic(self, request: STP425Request) -> tuple[bool, str]:
        """驗證STP425業務邏輯"""
        # 驗證證券代號格式 (4-6位數字或英文字母)
        if not request.stock_no or len(request.stock_no) < 4 or len(request.stock_no) > 6:
            return False, f"證券代號必須是4-6位數字或英文字母，目前值: {request.stock_no}"

        # 驗證數額格式 (整數13位以內)
        if not request.stk_shr.isdigit() or len(request.stk_shr) > 13:
            return False, f"數額必須是13位以內的整數，目前值: {request.stk_shr}"

        # 驗證數額不能為0
        if int(request.stk_shr) <= 0:
            return False, f"數額必須大於0，目前值: {request.stk_shr}"

        # 驗證匯出帳號和匯入帳號不能相同
        if request.out_account_no == request.in_account_no:
            return False, "匯出帳號和匯入帳號不能相同"

        # 驗證帳號長度格式
        if len(request.out_account_no) != 11:
            return False, f"匯出帳號必須是11位，目前長度: {len(request.out_account_no)}"

        if len(request.in_account_no) != 11:
            return False, f"匯入帳號必須是11位，目前長度: {len(request.in_account_no)}"

        return True, ""

    def _process_balance_transfer(self, request: STP425Request) -> tuple[bool, str]:
        """處理借入餘額匯撥邏輯"""
        try:
            logger.info(f"開始處理借入餘額匯撥 - 證券: {request.stock_no}, 數額: {request.stk_shr}")

            # 根據文件說明，所有欄位只進行讀取，無特殊驗證欄位
            self._log_processed_data(request)

            # 執行匯撥業務邏輯
            transfer_result = self._execute_balance_transfer(request)
            if not transfer_result[0]:
                return False, transfer_result[1]

            logger.info(f"借入餘額匯撥處理完成 - 匯出: {request.out_account_no} -> 匯入: {request.in_account_no}")

            return True, "借入餘額匯撥處理成功"

        except Exception as e:
            logger.error(f"借入餘額匯撥處理失敗: {str(e)}")
            return False, f"借入餘額匯撥處理失敗: {str(e)}"

    def _execute_balance_transfer(self, request: STP425Request) -> tuple[bool, str]:
        """執行借入餘額匯撥業務邏輯"""
        try:
            # 記錄匯撥操作
            logger.info(f"執行匯撥操作:")
            logger.info(f"  證券代號: {request.stock_no}")
            logger.info(f"  匯撥數額: {request.stk_shr}")
            logger.info(f"  匯出帳號: {request.out_account_no}")
            logger.info(f"  匯入帳號: {request.in_account_no}")

            # 這裡可以添加實際的匯撥業務邏輯
            # 例如：檢查餘額、執行轉移、更新資料庫等
            
            # 模擬匯撥成功
            logger.info("借入餘額匯撥操作執行成功")
            return True, "匯撥操作完成"

        except Exception as e:
            logger.error(f"匯撥操作執行失敗: {str(e)}")
            return False, f"匯撥操作失敗: {str(e)}"

    def _get_success_message(self) -> str:
        """取得成功訊息，匹配模板中定義的訊息"""
        return "借入餘額匯撥處理成功"

    def _log_processed_data(self, request: STP425Request) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STP425 借入餘額匯撥 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"匯出帳號長度: {request.out_account_no_len}")
        logger.info(f"匯出帳號: {request.out_account_no}")
        logger.info(f"匯入帳號長度: {request.in_account_no_len}")
        logger.info(f"匯入帳號: {request.in_account_no}")
        logger.info(f"證券代號長度: {request.stock_no_len}")
        logger.info(f"證券代號: {request.stock_no}")
        logger.info(f"數額長度: {request.stk_shr_len}")
        logger.info(f"數額: {request.stk_shr}")
        logger.info("=== 資料處理完成 ===")