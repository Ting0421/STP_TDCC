from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.xml_models import STP780Request
from app.utils.timezone import get_current_time


class STP780Handler(BaseUploadHandler):
    """STP780 證券商預收款券圈存/解圈通知處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "780"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP780請求資料"""
        try:
            # 建立STP780請求模型進行基本驗證
            stp780_request = STP780Request(**request_data)
            
            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stp780_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def _validate_business_logic(self, request: STP780Request) -> tuple[bool, str]:
        """驗證STP780業務邏輯"""
        # 驗證Type欄位 (0=款項, 1=證券)
        if request.type not in ["0", "1"]:
            return False, f"類別必須是0(款項)或1(證券)，目前值: {request.type}"

        # 驗證BalanceType欄位 (1=普通餘額, 2=借券餘額)
        if request.balance_type and request.balance_type not in ["1", "2"]:
            return False, f"部位類別必須是1(普通餘額)或2(借券餘額)，目前值: {request.balance_type}"

        # 驗證OperType欄位 (1=圈存通知, 2=解圈通知)
        if request.oper_type not in ["1", "2"]:
            return False, f"作業類別必須是1(圈存通知)或2(解圈通知)，目前值: {request.oper_type}"

        # 條件性驗證：當類別為證券(1)時，證券代號為必填
        if request.type == "1" and not request.stock_no:
            return False, "當類別為證券時，證券代號為必輸欄位"

        # 當類別為證券時，驗證證券代號格式
        if request.type == "1" and request.stock_no:
            if not request.stock_no.isdigit() or len(request.stock_no) < 4 or len(request.stock_no) > 6:
                return False, f"證券代號格式錯誤，應為4-6位數字，目前值: {request.stock_no}"

        return True, ""

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP780上傳邏輯"""
        try:
            stp780_request = STP780Request(**request_data)
            
            # 處理預收款券圈存/解圈通知邏輯
            processing_result = self._process_earmark_notice(stp780_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message(stp780_request.oper_type)
            
            type_name = self._get_type_name(stp780_request.type)
            oper_name = self._get_oper_type_name(stp780_request.oper_type)
            logger.info(f"STP780處理成功 - 帳號: {stp780_request.account_no}, 類別: {type_name}, 操作: {oper_name}")
            
            return True, success_message

        except Exception as e:
            logger.error(f"STP780處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"
    
    def _process_earmark_notice(self, request: STP780Request) -> tuple[bool, str]:
        """處理預收款券圈存/解圈通知邏輯"""
        try:
            # 記錄圈存/解圈通知請求
            type_name = self._get_type_name(request.type)
            oper_name = self._get_oper_type_name(request.oper_type)
            balance_name = self._get_balance_type_name(request.balance_type)
            
            logger.info(f"開始處理預收款券{oper_name} - 帳號: {request.account_no}, 類別: {type_name}")

            # 根據文件，所有欄位只進行讀取，只對指定欄位進行驗證
            self._log_processed_data(request, type_name, oper_name, balance_name)
            
            logger.info(f"預收款券{oper_name}處理完成 - 帳號: {request.account_no}, 類別: {type_name}")
            
            return True, f"預收款券{oper_name}處理成功"

        except Exception as e:
            logger.error(f"預收款券圈存/解圈通知處理失敗: {str(e)}")
            return False, f"預收款券圈存/解圈通知處理失敗: {str(e)}"

    def _get_type_name(self, type_code: str) -> str:
        """取得類別名稱"""
        type_names = {
            "0": "款項",
            "1": "證券"
        }
        return type_names.get(type_code, f"未知類別({type_code})")

    def _get_balance_type_name(self, balance_type: str) -> str:
        """取得部位類別名稱"""
        if not balance_type:
            return "無部位類別"
        balance_type_names = {
            "1": "普通餘額",
            "2": "借券餘額"
        }
        return balance_type_names.get(balance_type, f"未知部位類別({balance_type})")

    def _get_oper_type_name(self, oper_type: str) -> str:
        """取得作業類別名稱"""
        oper_type_names = {
            "1": "圈存通知",
            "2": "解圈通知"
        }
        return oper_type_names.get(oper_type, f"未知作業類別({oper_type})")

    def _get_success_message(self, oper_type: str) -> str:
        """根據作業類別取得成功訊息，匹配模板中定義的訊息"""
        messages = {
            "1": "款券圈存通知處理成功",
            "2": "款券解圈通知處理成功"
        }
        return messages.get(oper_type, "證券商預收款券圈存/解圈通知處理成功")

    def _log_processed_data(self, request: STP780Request, type_name: str, oper_name: str, balance_name: str) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STP780 證券商預收款券圈存/解圈通知 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"證券商帳號: {request.account_no}")
        
        if request.stock_no:
            logger.info(f"證券代號: {request.stock_no}")
        
        logger.info(f"類別: {type_name} ({request.type})")
        logger.info(f"金額/股數: {request.stk_shr}")
        
        if request.balance_type:
            logger.info(f"部位類別: {balance_name} ({request.balance_type})")
        
        logger.info(f"作業類別: {oper_name} ({request.oper_type})")
        
        if request.record_no:
            logger.info(f"傳輸編號: {request.record_no}")
        
        logger.info("=== 圈存/解圈通知處理完成 ===")