import os
from datetime import datetime
from typing import Optional
from loguru import logger

from app.core.tdcc_error_handler import TDCCErrorHandler
from app.services.sftp_service import SFTPService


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
    
    def generate_error_xml_file(
        self, 
        error_message: str, 
        function_code: str,
        request_data: dict
    ) -> Optional[str]:
        """產生錯誤訊息 XML 檔案並回傳檔案路徑
        
        失敗時將錯誤訊息儲存為 XML 檔案
        """
        try:
            # 產生錯誤 XML 內容
            # 直接生成 BlueStar XML，不包裝 SOAP
            from app.core.soap_template_manager import TDCCResponseBuilder
            builder = TDCCResponseBuilder()
            error_xml = builder.build_business_logic_error(
                function_code, error_message
            )
            
            # 產生錯誤檔案名稱（遵循 TDCC 標準格式，只是副檔名改為 .xml）
            broker_no = request_data.get('brk_cod', request_data.get('broker_no', '1480'))
            tx_cod = function_code.replace('F_FTP', '')
            date_str = datetime.now().strftime("%Y%m%d")
            
            # 從 request_data 提取參數
            option1 = request_data.get('option1', '1')
            option2 = request_data.get('option2', '1')
            file_no = request_data.get('file_no', '000000')  # 使用接收到的 FileNo
            
            # 根據不同的 FPC 功能生成對應的檔名格式
            if tx_cod == "165":
                # FPC165: 參加人_交易代號_日期_option1_option2_FileNo
                error_filename = f"{broker_no}_{tx_cod}_{date_str}_{option1}_{option2}_{file_no}.xml"
            elif tx_cod == "167":
                # FPC167: 參加人_交易代號_日期_option1_FileNo
                error_filename = f"{broker_no}_{tx_cod}_{date_str}_{option1}_{file_no}.xml"
            else:
                # 通用格式
                error_filename = f"{broker_no}_{tx_cod}_{date_str}_{option1}_{file_no}.xml"
            error_file_path = os.path.join("data/files", error_filename)
            
            # 確保目錄存在
            os.makedirs(os.path.dirname(error_file_path), exist_ok=True)
            
            # 寫入錯誤 XML 檔案
            with open(error_file_path, 'w', encoding='utf-8') as f:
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
        self, 
        error_message: str, 
        function_code: str,
        request_data: dict,
        upload_error_xml: bool = True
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
            error_file_path = self.generate_error_xml_file(
                error_message, function_code, request_data
            )
            
            if error_file_path:
                # 上傳錯誤 XML 到 SFTP
                upload_success = self.upload_file_to_sftp(error_file_path)
                
                if upload_success:
                    filename = os.path.basename(error_file_path)
                    return self.generate_success_response(filename)
        
        # 如果無法產生或上傳錯誤檔案，使用預設錯誤檔案格式
        tx_cod = function_code.replace('F_FTP', '')
        date_str = datetime.now().strftime('%Y%m%d')
        file_no = request_data.get('file_no', '000000')
        option1 = request_data.get('option1', '1')
        broker_no = request_data.get('brk_cod', '1480')
        
        if tx_cod == "165":
            option2 = request_data.get('option2', '1')
            error_filename = f"{broker_no}_{tx_cod}_{date_str}_{option1}_{option2}_{file_no}.xml"
        else:
            error_filename = f"{broker_no}_{tx_cod}_{date_str}_{option1}_{file_no}.xml"
        
        return self.generate_success_response(error_filename)