"""
AutoFTP_Manage Handler - SFTP 密碼管理功能
處理 SFTP 登入密碼和壓縮密碼的變更請求
"""

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.base_xml_model import APIResponse


class STPAutoFTP_ManageHandler(BaseUploadHandler):
    """SFTP 密碼管理處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "AutoFTP_Manage"

    def validate_request(self, request_data: dict) -> tuple[bool, str]:
        """
        驗證 AutoFTP_Manage 請求

        必要欄位:
        - RqUid: 唯一識別碼 (從 header 物件或頂層鍵讀取)
        - App: 應用類型 (XML)
        - broker_no: 券商代號 (小寫)
        - txn_id: 交易類型 (小寫，FTP: 登入密碼, TXT: 壓縮密碼)
        - txn_time: 交易時間 (小寫，YYYYMMDDHHMMSS)
        - password: 原密碼 (小寫)
        - new_password: 新密碼 (小寫)
        - confirm_password: 確認新密碼 (小寫)
        """

        # 檢查 RqUid（可能在頂層或 header 中）
        rq_uid = request_data.get("RqUid", "")
        if not rq_uid:
            header = request_data.get("header")
            if header and hasattr(header, "rq_uid"):
                rq_uid = header.rq_uid
        
        if not rq_uid:
            return False, "缺少必要欄位: RqUid"

        # 檢查小寫欄位名
        required_fields = ["broker_no", "txn_id", "txn_time", "password", "new_password", "confirm_password"]

        for field in required_fields:
            if field not in request_data or not request_data[field]:
                field_display = {
                    "broker_no": "BrokerNo",
                    "txn_id": "TxnId",
                    "txn_time": "TxnTime",
                    "password": "Password",
                    "new_password": "NewPassword",
                    "confirm_password": "ConfirmPassword"
                }.get(field, field)
                return False, f"缺少必要欄位: {field_display}"

        # 驗證 TxnId
        txn_id = request_data.get("txn_id", "").upper()
        if txn_id not in ["FTP", "TXT"]:
            return False, f"TxnId 必須為 FTP 或 TXT，目前為: {txn_id}"

        # 驗證新密碼與確認密碼一致
        new_password = request_data.get("new_password", "")
        confirm_password = request_data.get("confirm_password", "")
        if new_password != confirm_password:
            return False, "新密碼與確認密碼不一致"

        return True, "驗證通過"

    def process_upload(self, request_data: dict) -> tuple[bool, str]:
        """
        處理 SFTP 密碼變更請求

        模擬密碼變更流程:
        1. 驗證原密碼 (模擬：總是成功)
        2. 變更密碼 (模擬：總是成功)
        3. 回覆成功訊息
        """
        try:
            # 驗證請求
            is_valid, message = self.validate_request(request_data)
            if not is_valid:
                logger.warning(f"AutoFTP_Manage 驗證失敗: {message}")
                return False, message

            # 取得請求參數（使用小寫欄位名）
            rq_uid = request_data.get("RqUid", "")
            if not rq_uid:
                header = request_data.get("header")
                if header and hasattr(header, "rq_uid"):
                    rq_uid = header.rq_uid
                    
            broker_no = request_data.get("broker_no", "")
            txn_id = request_data.get("txn_id", "")
            txn_time = request_data.get("txn_time", "")

            logger.info(f"處理 AutoFTP_Manage 請求 - BrokerNo: {broker_no}, TxnId: {txn_id}, RqUid: {rq_uid}")

            # 模擬密碼變更成功
            response_xml = self._generate_success_response(rq_uid, broker_no, txn_id)

            logger.info(f"AutoFTP_Manage 處理成功 - BrokerNo: {broker_no}, TxnId: {txn_id}")

            return True, response_xml

        except Exception as e:
            logger.error(f"AutoFTP_Manage 處理失敗: {str(e)}")
            error_xml = self._generate_error_xml(request_data, f"系統錯誤: {str(e)}")
            return False, error_xml

    def handle_request(self, request_data: dict) -> APIResponse:
        """處理Upload請求的主要入口 - 重寫以直接返回 XML"""
        try:
            logger.info(f"開始處理Upload請求: {self.function_code}")

            is_success, xml_content = self.process_upload(request_data)

            if is_success:
                logger.info(f"Upload處理成功: {xml_content[:200]}...")
                # 直接返回 XML，不經過標準化包裝
                return APIResponse(
                    success=True,
                    message="處理成功",
                    data={"response_xml": xml_content, "function_code": self.function_code}
                )

            logger.error(f"Upload處理失敗: {xml_content}")
            # 錯誤也直接返回 XML
            return APIResponse(
                success=False,
                message="處理失敗",
                data={"response_xml": xml_content, "function_code": self.function_code}
            )

        except Exception as e:
            error_msg = f"Upload處理過程中發生錯誤: {str(e)}"
            logger.error(error_msg)
            rq_uid = request_data.get("RqUid", "")
            if not rq_uid:
                header = request_data.get("header")
                if header and hasattr(header, "rq_uid"):
                    rq_uid = header.rq_uid
            error_xml = self._generate_error_xml_simple(rq_uid, error_msg)
            return APIResponse(
                success=False,
                message=error_msg,
                data={"response_xml": error_xml, "function_code": self.function_code}
            )

    def _generate_success_response(self, rq_uid: str, broker_no: str, txn_id: str) -> str:
        """產生成功回應 XML"""
        txn_id_upper = txn_id.upper()
        password_type = "登入密碼" if txn_id_upper == "FTP" else "壓縮密碼"

        response_xml = f'''<BlueStar MsgName="AutoFTP_Manage"
      xmlns="http://www.cedar.com.tw/bluestar/"
      RqUid="{rq_uid}"
      Status="0">
    <StatusCode>0</StatusCode>
    <BrokerNo>{broker_no}</BrokerNo>
    <TxnId>{txn_id_upper}</TxnId>
    <Response>{password_type}變更成功</Response>
</BlueStar>'''

        return response_xml

    def _generate_error_xml(self, request_data: dict, error_message: str) -> str:
        """產生錯誤回應 XML"""
        rq_uid = request_data.get("RqUid", "")
        if not rq_uid:
            header = request_data.get("header")
            if header and hasattr(header, "rq_uid"):
                rq_uid = header.rq_uid
                
        broker_no = request_data.get("broker_no", "")
        txn_id = request_data.get("txn_id", "").upper()

        response_xml = f'''<BlueStar MsgName="AutoFTP_Manage"
      xmlns="http://www.cedar.com.tw/bluestar/"
      RqUid="{rq_uid}"
      Status="1">
    <StatusCode>1</StatusCode>
    <BrokerNo>{broker_no}</BrokerNo>
    <TxnId>{txn_id}</TxnId>
    <Response>{error_message}</Response>
</BlueStar>'''

        return response_xml
    
    def _generate_error_xml_simple(self, rq_uid: str, error_message: str) -> str:
        """產生簡單錯誤回應 XML（異常情況）"""
        response_xml = f'''<BlueStar MsgName="AutoFTP_Manage"
      xmlns="http://www.cedar.com.tw/bluestar/"
      RqUid="{rq_uid}"
      Status="1">
    <StatusCode>1</StatusCode>
    <Response>{error_message}</Response>
</BlueStar>'''

        return response_xml
