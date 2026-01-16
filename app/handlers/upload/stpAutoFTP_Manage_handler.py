"""
AutoFTP_Manage Handler - SFTP 密碼管理功能
處理 SFTP 登入密碼和壓縮密碼的變更請求
"""

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.handler_result import HandlerResult


class STPAutoFTP_ManageHandler(BaseUploadHandler):
    """SFTP 密碼管理處理器"""

    def validate_request(self, request_data: dict) -> tuple[bool, str]:
        """
        驗證 AutoFTP_Manage 請求

        必要欄位:
        - RqUid: 唯一識別碼 (UUID 格式: 8-4-4-4-12)
        - App: 應用類型 (XML)
        - BrokerNo: 券商代號
        - TxnId: 交易類型 (FTP: 登入密碼, TXT: 壓縮密碼)
        - TxnTime: 交易時間 (YYYYMMDDHHMMSS)
        - Password: 原密碼
        - NewPassword: 新密碼
        - ConfirmPassword: 確認新密碼
        """
        required_fields = ["RqUid", "App", "BrokerNo", "TxnId", "TxnTime", "Password", "NewPassword", "ConfirmPassword"]

        for field in required_fields:
            if field not in request_data or not request_data[field]:
                return False, f"缺少必要欄位: {field}"

        # 驗證 TxnId
        txn_id = request_data.get("TxnId", "").upper()
        if txn_id not in ["FTP", "TXT"]:
            return False, f"TxnId 必須為 FTP 或 TXT，目前為: {txn_id}"

        # 驗證新密碼與確認密碼一致
        new_password = request_data.get("NewPassword", "")
        confirm_password = request_data.get("ConfirmPassword", "")
        if new_password != confirm_password:
            return False, "新密碼與確認密碼不一致"

        # 驗證 App 類型
        app = request_data.get("App", "").upper()
        if app != "XML":
            return False, f"App 必須為 XML，目前為: {app}"

        return True, "驗證通過"

    def process_upload(self, request_data: dict) -> HandlerResult:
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
                return self._generate_error_response(request_data, message)

            # 取得請求參數
            rq_uid = request_data.get("RqUid", "")
            broker_no = request_data.get("BrokerNo", "")
            txn_id = request_data.get("TxnId", "")
            txn_time = request_data.get("TxnTime", "")

            logger.info(f"處理 AutoFTP_Manage 請求 - BrokerNo: {broker_no}, TxnId: {txn_id}, RqUid: {rq_uid}")

            # 模擬密碼變更成功
            # 在實際環境中，這裡應該:
            # 1. 驗證原密碼
            # 2. 更新 SFTP 或檔案壓縮密碼
            # 3. 記錄變更日誌

            response_xml = self._generate_success_response(request_data)

            logger.info(f"AutoFTP_Manage 處理成功 - BrokerNo: {broker_no}, TxnId: {txn_id}")

            return HandlerResult(
                success=True,
                message="SFTP 密碼變更成功",
                data={"response_xml": response_xml},
            )

        except Exception as e:
            logger.error(f"AutoFTP_Manage 處理失敗: {str(e)}")
            return self._generate_error_response(request_data, f"系統錯誤: {str(e)}")

    def _generate_success_response(self, request_data: dict) -> str:
        """產生成功回應 XML"""
        rq_uid = request_data.get("RqUid", "")
        broker_no = request_data.get("BrokerNo", "")
        txn_id = request_data.get("TxnId", "")

        password_type = "登入密碼" if txn_id.upper() == "FTP" else "壓縮密碼"

        response_xml = f'''<BlueStar MsgName="AutoFTP_Manage"
      xmlns="http://www.cedar.com.tw/bluestar/"
      RqUid="{rq_uid}"
      Status="0">
    <StatusCode>0</StatusCode>
    <BrokerNo>{broker_no}</BrokerNo>
    <TxnId>{txn_id}</TxnId>
    <Response>{password_type}變更成功</Response>
</BlueStar>'''

        return response_xml

    def _generate_error_response(self, request_data: dict, error_message: str) -> HandlerResult:
        """產生錯誤回應"""
        rq_uid = request_data.get("RqUid", "")
        broker_no = request_data.get("BrokerNo", "")
        txn_id = request_data.get("TxnId", "")

        response_xml = f'''<BlueStar MsgName="AutoFTP_Manage"
      xmlns="http://www.cedar.com.tw/bluestar/"
      RqUid="{rq_uid}"
      Status="1">
    <StatusCode>1</StatusCode>
    <BrokerNo>{broker_no}</BrokerNo>
    <TxnId>{txn_id}</TxnId>
    <Response>{error_message}</Response>
</BlueStar>'''

        return HandlerResult(
            success=False,
            message=error_message,
            data={"response_xml": response_xml},
        )
