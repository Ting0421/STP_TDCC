from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler


class STP146Handler(BaseUploadHandler):
    """STP146 開戶基本資料變更處理器"""
    
    def __init__(self):
        super().__init__()
        self.function_code = "146"
        
    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP146請求資料 (使用模板驗證)"""
        # 使用模板進行完整驗證
        is_valid, error_msg = self._validate_using_template(request_data)
        if not is_valid:
            return False, error_msg
        
        # STP146專用的額外驗證邏輯
        change_item = request_data.get("ChangeItem", "")
        change_data = request_data.get("ChangeData", "")
        
        # 根據變更項目進行特定驗證
        is_valid, error_msg = self._validate_change_item_specific_rules(change_item, change_data, request_data)
        if not is_valid:
            return False, error_msg
        
        return True, ""
    
    def _validate_change_item_specific_rules(self, change_item: str, change_data: str, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """根據變更項目代號進行特定驗證"""
        # 從模板取得變更項目驗證規則
        validation_rules = self.template_manager.get_validation_rules(self.function_code)
        change_item_validations = validation_rules.get("change_item_validations", {}).get(change_item, {})
        
        if not change_item_validations:
            # 如果模板中沒有定義該變更項目的規則，允許通過
            return True, ""
        
        # 檢查最大長度
        max_length = change_item_validations.get("max_length")
        if max_length and len(change_data) > max_length:
            description = change_item_validations.get("description", f"變更項目{change_item}")
            return False, f"{description}超過最大長度限制({max_length}字)"
        
        # 檢查正規表達式驗證
        validation_pattern = change_item_validations.get("validation")
        if validation_pattern:
            import re
            if not re.match(validation_pattern, change_data):
                description = change_item_validations.get("description", f"變更項目{change_item}")
                return False, f"{description}格式錯誤"
        
        # 特殊處理：戶名變更(06)時檢查ChangeData2
        if change_item == "06":
            change_data2 = request_data.get("ChangeData2", "")
            if change_data2 and len(change_data2) > 50:  # 戶名2也有50字限制
                return False, "戶名2超過最大長度限制(50字)"
        
        return True, ""
    
    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP146上傳邏輯"""
        try:
            account_no = request_data.get("AccountNo")
            change_item = request_data.get("ChangeItem")
            change_data = request_data.get("ChangeData")
            change_data2 = request_data.get("ChangeData2", "")
            
            # 變更項目代號對應說明
            change_item_names = {
                "03": "戶別",
                "04": "出生日期",
                "05": "電話號碼1", 
                "06": "戶名",
                "07": "戶籍地址",
                "08": "通訊地址",
                "09": "電話號碼2",
                "10": "法定代理人",
                "13": "證金代號",
                "14": "通訊郵遞區號",
                "15": "查詢密碼",
                "16": "款項帳號",
                "17": "手機號碼",
                "18": "電子信箱"
            }
            
            change_item_name = change_item_names.get(change_item, f"項目{change_item}")
            
            logger.info(f"處理開戶基本資料變更: 帳號={account_no}, 變更項目={change_item_name}, 變更資料={change_data}")
            
            # 這裡應該實作實際的業務邏輯，例如：
            # 1. 檢查帳號是否存在
            # 2. 驗證變更權限
            # 3. 更新資料庫
            # 4. 記錄變更歷史
            # 5. 記錄審計日誌等
            
            # 目前僅進行資料讀取處理（根據文檔說明）
            self._log_processed_data(request_data, change_item_name)
            
            # 從模板取得成功訊息
            success_message = self.template_manager.get_success_message(self.function_code, "processed")
            
            return True, success_message
            
        except Exception as e:
            # 從模板取得錯誤訊息格式
            error_msg = self.template_manager.get_error_message(self.function_code, str(e))
            logger.error(error_msg)
            return False, error_msg
    
    def _log_processed_data(self, request_data: Dict[str, Any], change_item_name: str) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STP146 開戶基本資料變更 ===")
        logger.info(f"交易代號: {request_data.get('TxCod')}")
        logger.info(f"連線參加人代號: {request_data.get('BrkCod')}")
        logger.info(f"操作參加人代號: {request_data.get('ExeBrkCod')}")
        logger.info(f"帳號: {request_data.get('AccountNo')}")
        logger.info(f"變更項目: {change_item_name} ({request_data.get('ChangeItem')})")
        logger.info(f"變更後資料: {request_data.get('ChangeData')}")
        
        change_data2 = request_data.get('ChangeData2')
        if change_data2:
            logger.info(f"變更後資料2: {change_data2}")
        
        logger.info("=== 資料變更處理完成 ===")