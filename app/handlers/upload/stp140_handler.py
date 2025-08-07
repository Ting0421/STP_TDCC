from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler


class STP140Handler(BaseUploadHandler):
    """STP140 開戶基本資料建檔處理器"""
    
    def __init__(self):
        super().__init__()
        self.function_code = "140"
        
    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP140請求資料 (使用模板驗證)"""
        # 使用模板進行完整驗證
        return self._validate_using_template(request_data)
    
    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP140上傳邏輯"""
        try:
            account_no = request_data.get("AccountNo")
            name = request_data.get("Name")
            id_no = request_data.get("IdNo")
            
            logger.info(f"處理開戶基本資料建檔: 帳號={account_no}, 戶名={name}, 身份證={id_no}")
            
            # 這裡應該實作實際的業務邏輯，例如：
            # 1. 檢查帳號是否已存在
            # 2. 驗證身份證字號
            # 3. 將資料寫入資料庫
            # 4. 記錄審計日誌等
            
            # 目前僅進行資料讀取處理（根據文檔說明）
            self._log_processed_data(request_data)
            
            # 從模板取得成功訊息
            success_message = self.template_manager.get_success_message(self.function_code, "processed")
            
            return True, success_message
            
        except Exception as e:
            # 從模板取得錯誤訊息格式
            error_msg = self.template_manager.get_error_message(self.function_code, str(e))
            logger.error(error_msg)
            return False, error_msg
    
    def _log_processed_data(self, request_data: Dict[str, Any]) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STP140 開戶基本資料建檔 ===")
        logger.info(f"交易代號: {request_data.get('TxCod')}")
        logger.info(f"連線參加人代號: {request_data.get('BrkCod')}")
        logger.info(f"操作參加人代號: {request_data.get('ExeBrkCod')}")
        logger.info(f"帳號: {request_data.get('AccountNo')}")
        logger.info(f"戶名: {request_data.get('Name')}")
        logger.info(f"戶名2: {request_data.get('Name2')}")
        logger.info(f"身份證字號: {request_data.get('IdNo')}")
        logger.info(f"營利事業統一編號: {request_data.get('BusNo')}")
        logger.info(f"戶別: {request_data.get('ActType')}")
        logger.info(f"出生日期: {request_data.get('Birthday')}")
        logger.info(f"電話號碼: {request_data.get('TelNo')}")
        logger.info(f"電話號碼2: {request_data.get('TelNo2')}")
        logger.info(f"戶籍地址: {request_data.get('RegAddr')}")
        logger.info(f"通訊地址: {request_data.get('MailAddr')}")
        logger.info(f"郵遞區號: {request_data.get('Zone')}")
        logger.info(f"法定代理人: {request_data.get('Agent')}")
        logger.info(f"證金代號: {request_data.get('BankCod')}")
        logger.info(f"查詢密碼: {request_data.get('InqPwd')}")
        logger.info(f"款項帳號: {request_data.get('BankActNo')}")
        logger.info(f"投信投顧代號: {request_data.get('CINo')}")
        logger.info(f"手機號碼: {request_data.get('MobilePhone')}")
        logger.info(f"電子信箱: {request_data.get('eMail')}")
        logger.info(f"開立手機存摺: {request_data.get('ePassBook')}")
        logger.info("=== 資料處理完成 ===")