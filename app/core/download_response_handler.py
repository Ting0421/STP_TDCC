import os
from typing import Optional

from loguru import logger

from app.core.soap_template_manager import TDCCResponseBuilder
from app.services.download_xml_template_manager import DownloadXMLTemplateManager
from app.services.sftp_service import SFTPService
from app.utils.tdcc_naming import TDCCNamingUtils


class DownloadResponseHandler:
    """Download 功能回應處理器

    統一處理 Download 功能的成功/失敗回應
    符合 TDCC 規範：「產生檔案成功，檔案名稱{檔案名稱}」
    """

    def __init__(self):
        self.sftp_service = SFTPService()

    def generate_success_response(self, filename: str) -> str:
        """生成 Download 成功回應訊息

        格式: "產生檔案成功，檔案名稱{檔案名稱}"
        """
        return f"產生檔案成功，檔案名稱{filename}"

    def generate_error_xml_file_from_xml(
        self, error_xml: str, function_code: str, request_data: dict = None
    ) -> Optional[str]:
        """從已生成的XML內容直接產生錯誤檔案 - 使用模板驅動的命名邏輯"""
        try:
            if request_data:
                # 使用統一的TDCCNamingUtils模板驅動檔案命名
                template_manager = DownloadXMLTemplateManager()
                error_filename = TDCCNamingUtils.generate_filename_from_template(
                    request_data, function_code, template_manager, ".xml"
                )
            else:
                # 沒有請求資料時的備用命名

                error_filename = TDCCNamingUtils._generate_fallback_filename({}, function_code, ".xml")

            # 確保 data/files 目錄存在
            os.makedirs("data/files", exist_ok=True)
            error_file_path = os.path.join("data/files", error_filename)

            # 包裝XML到SOAP envelope中
            soap_wrapped_xml = self._wrap_xml_in_soap_envelope(error_xml)

            # 寫入錯誤 XML 檔案
            with open(error_file_path, "w", encoding="utf-8") as f:
                f.write(soap_wrapped_xml)

            logger.info(f"錯誤XML檔案已生成: {error_file_path}")
            return error_file_path

        except Exception as e:
            logger.error(f"產生錯誤XML檔案失敗: {str(e)}")
            return None

    def _wrap_xml_in_soap_envelope(self, xml_content: str) -> str:
        """將XML內容包裝到SOAP envelope中"""
        return f"""<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
    <soap:Body>
        <SubmitXmlSyncResponse xmlns="http://www.cedar.com.tw/bluestar/">
            {xml_content}
        </SubmitXmlSyncResponse>
    </soap:Body>
</soap:Envelope>"""

    def generate_error_xml_file(self, error_message: str, function_code: str, request_data: dict) -> Optional[str]:
        """產生錯誤訊息 XML 檔案並回傳檔案路徑

        失敗時將錯誤訊息儲存為 XML 檔案
        """
        try:
            # 產生錯誤 XML 內容
            # 直接生成 BlueStar XML，不包裝 SOAP
            builder = TDCCResponseBuilder()
            error_xml = builder.build_business_logic_error(function_code, error_message)

            # 使用統一的TDCCNamingUtils模板驅動檔案命名邏輯
            template_manager = DownloadXMLTemplateManager()
            error_filename = TDCCNamingUtils.generate_filename_from_template(
                request_data, function_code, template_manager, ".xml"
            )
            error_file_path = os.path.join("data/files", error_filename)

            # 確保目錄存在
            os.makedirs(os.path.dirname(error_file_path), exist_ok=True)

            # 寫入錯誤 XML 檔案
            with open(error_file_path, "w", encoding="utf-8") as f:
                f.write(f'<?xml version="1.0" encoding="utf-8"?>\n{error_xml}')

            logger.info(f"產生錯誤 XML 檔案: {error_file_path}")
            return error_file_path

        except Exception as e:
            logger.error(f"產生錯誤 XML 檔案失敗: {str(e)}")
            return None

    def upload_file_to_sftp(self, local_file_path: str, remote_filename: Optional[str] = None) -> bool:
        """上傳檔案到 SFTP 伺服器"""
        try:
            if not os.path.exists(local_file_path):
                logger.error(f"本地檔案不存在: {local_file_path}")
                return False

            if not remote_filename:
                remote_filename = os.path.basename(local_file_path)

            remote_path = f"files/{remote_filename}"

            success = self.sftp_service.upload_file(local_file_path, remote_path)

            if success:
                logger.info(f"檔案上傳成功: {remote_path}")
            else:
                logger.error(f"檔案上傳失敗: {remote_path}")

            return success

        except Exception as e:
            logger.error(f"上傳檔案到 SFTP 失敗: {str(e)}")
            return False

    def handle_success(self, file_path: str, upload_to_sftp: bool = True) -> str:
        """處理 Download 成功情況

        Args:
            file_path: 本地產生的檔案路徑
            upload_to_sftp: 是否上傳到 SFTP

        Returns:
            符合規範的成功回應訊息
        """
        filename = os.path.basename(file_path)

        if upload_to_sftp:
            upload_success = self.upload_file_to_sftp(file_path)
            if not upload_success:
                logger.warning(f"SFTP 上傳失敗，但檔案已產生: {filename}")

        return self.generate_success_response(filename)

    def handle_failure(
        self, error_message: str, function_code: str, request_data: dict, upload_error_xml: bool = True
    ) -> str:
        """處理 Download 失敗情況

        Args:
            error_message: 錯誤訊息
            function_code: 功能代碼
            request_data: 請求資料
            upload_error_xml: 是否上傳錯誤 XML

        Returns:
            符合規範的錯誤回應訊息（仍使用檔案格式）
        """
        if upload_error_xml:
            error_file_path = self.generate_error_xml_file(error_message, function_code, request_data)

            if error_file_path:
                # 上傳錯誤 XML 到 SFTP
                upload_success = self.upload_file_to_sftp(error_file_path)

                if upload_success:
                    filename = os.path.basename(error_file_path)
                    return self.generate_success_response(filename)

        # 如果無法產生或上傳錯誤檔案，使用統一的TDCCNamingUtils模板驅動格式
        template_manager = DownloadXMLTemplateManager()
        error_filename = TDCCNamingUtils.generate_filename_from_template(
            request_data, function_code, template_manager, ".xml"
        )

        return self.generate_success_response(error_filename)
