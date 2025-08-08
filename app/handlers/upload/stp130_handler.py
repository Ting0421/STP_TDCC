from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.xml_models import STP130Request
from app.utils.timezone import get_current_time


class STP130Handler(BaseUploadHandler):
    """STP130 存券匯撥處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "130"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP130請求資料"""
        try:
            # 建立STP130請求模型進行基本驗證
            stp130_request = STP130Request(**request_data)
            
            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stp130_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def _validate_business_logic(self, request: STP130Request) -> tuple[bool, str]:
        """驗證STP130業務邏輯"""
        # 根據文件，所有欄位只進行讀取，沒有特殊驗證需求
        # 但我們仍進行基本的格式驗證
        
        # 驗證匯出帳號不能與匯入帳號相同
        if request.out_account_no == request.in_account_no:
            return False, f"匯出帳號與匯入帳號不能相同: {request.out_account_no}"

        # 驗證數額不能為0或負數
        try:
            amount = int(request.stk_shr)
            if amount <= 0:
                return False, f"數額必須大於0，目前值: {request.stk_shr}"
        except ValueError:
            return False, f"數額格式錯誤，必須為數字，目前值: {request.stk_shr}"

        return True, ""

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP130上傳邏輯"""
        try:
            stp130_request = STP130Request(**request_data)
            
            # 處理存券匯撥邏輯
            processing_result = self._process_stock_transfer(stp130_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message()
            
            logger.info(f"STP130處理成功 - 從 {stp130_request.out_account_no} 匯撥到 {stp130_request.in_account_no}, 證券: {stp130_request.stock_no}, 數額: {stp130_request.stk_shr}")
            
            return True, success_message

        except Exception as e:
            logger.error(f"STP130處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"
    
    def _process_stock_transfer(self, request: STP130Request) -> tuple[bool, str]:
        """處理存券匯撥邏輯"""
        try:
            # 記錄存券匯撥請求
            logger.info(f"開始處理存券匯撥 - 從 {request.out_account_no} 匯撥到 {request.in_account_no}")

            # 根據文件，所有欄位只進行讀取
            self._log_processed_data(request)
            
            # 模擬存券匯撥處理邏輯
            # 實際環境中，這裡會進行:
            # 1. 檢查匯出帳號餘額是否足夠
            # 2. 檢查匯入帳號狀態是否正常
            # 3. 執行存券匯撥操作
            # 4. 記錄交易日誌
            
            logger.info(f"存券匯撥處理完成 - 證券代號: {request.stock_no}, 數額: {request.stk_shr}")
            
            return True, "存券匯撥處理成功"

        except Exception as e:
            logger.error(f"存券匯撥處理失敗: {str(e)}")
            return False, f"存券匯撥處理失敗: {str(e)}"

    def _get_success_message(self) -> str:
        """取得成功訊息，匹配模板中定義的訊息"""
        return "存券匯撥處理成功"

    def _log_processed_data(self, request: STP130Request) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STP130 存券匯撥 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"匯出帳號: {request.out_account_no}")
        logger.info(f"匯入帳號: {request.in_account_no}")
        logger.info(f"證券代號: {request.stock_no}")
        logger.info(f"數額: {request.stk_shr}")
        
        # 判斷可能的證券類型
        security_type = self._get_security_type_hint(request.stock_no)
        logger.info(f"證券類型推測: {security_type}")
        
        logger.info("=== 存券匯撥處理完成 ===")

    def _get_security_type_hint(self, stock_no: str) -> str:
        """根據證券代號推測證券類型（僅供日誌參考）"""
        if not stock_no:
            return "未知"
        
        # 簡單的推測邏輯
        if stock_no.isdigit():
            if len(stock_no) == 4:
                return "股票"
            elif len(stock_no) == 6:
                return "可能為ETF或其他證券"
        else:
            return "債券或其他證券"
        
        return "證券"