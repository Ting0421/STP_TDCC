import os
from typing import Dict, Any, Optional
from app.handlers.base_handler import BaseHandler
from app.models.xml_models import APIResponse, FPC165Request
from app.utils.timezone import get_current_time, format_display_datetime, get_date_string
from app.utils.tdcc_naming import TDCCNamingUtils
from app.formats.config_driven_formatter import ConfigDrivenFormatter
from loguru import logger


class FPC165Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        config_path = "./config/formats/fpc165_formats.yaml"
        self.formatter = ConfigDrivenFormatter(config_path)
    
    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 解析FPC165請求
            fpc165_request = FPC165Request(**request_data)
            
            # 模擬生成存券交易日結資料
            response_file = self.generate_response_file(request_data)
            
            # 根據Option1決定訊息
            option1 = fpc165_request.option1
            report_type = "存券交易日結單" if option1 == "1" else "存券交易異動單"
            
            return APIResponse(
                success=True,
                message=f"FPC165{report_type}收檔處理完成",
                data={
                    "tx_cod": fpc165_request.tx_cod,
                    "brk_cod": fpc165_request.brk_cod,
                    "broker_no": fpc165_request.broker_no,
                    "stock_no": fpc165_request.stock_no,
                    "option1": fpc165_request.option1,
                    "option2": fpc165_request.option2,
                    "report_type": report_type,
                    "processed_time": get_current_time().isoformat()
                },
                file_path=response_file
            )
            
        except Exception as e:
            logger.error(f"FPC165處理失敗: {str(e)}")
            return APIResponse(
                success=False,
                message=f"FPC165處理失敗: {str(e)}"
            )
    
    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        try:
            # 取得TDCC命名參數
            participant_code = request_data.get('brk_cod', '9800')
            transaction_code = '165'
            stock_no = request_data.get('stock_no', '999999')
            option1 = request_data.get('option1', '1')
            option2 = request_data.get('option2', '1')
            options = [stock_no, option1, option2] if stock_no != '999999' else [option1, option2]
            sequence = TDCCNamingUtils.parse_sequence_number(request_data)
            
            # 確保目錄存在
            output_dir = "./data/files"
            os.makedirs(output_dir, exist_ok=True)
            
            # 生成臨時TXT檔案
            txt_filename = TDCCNamingUtils.generate_temp_txt_filename(
                participant_code, transaction_code, options, sequence
            )
            txt_file_path = os.path.join(output_dir, txt_filename)
            
            # 生成TDCC格式內容
            content = self._generate_tdcc_format(request_data)
            
            with open(txt_file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # 生成ZIP檔案
            zip_filename = TDCCNamingUtils.generate_success_filename(
                participant_code, transaction_code, options, sequence
            )
            zip_file_path = os.path.join(output_dir, zip_filename)
            
            if TDCCNamingUtils.create_zip_from_txt(txt_file_path, zip_file_path):
                # 刪除臨時TXT檔案
                os.remove(txt_file_path)
                logger.info(f"FPC165回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("ZIP檔案創建失敗")
                return None
            
        except Exception as e:
            logger.error(f"FPC165檔案生成失敗: {str(e)}")
            # 生成錯誤XML檔案
            return self._generate_error_file(request_data, str(e))
    
    def _generate_tdcc_format(self, request_data: Dict[str, Any]) -> str:
        """使用配置驅動格式化器生成檔案內容"""
        
        # 根據Option1決定格式
        option1 = request_data.get('option1', '1')
        format_name = 'daily_settlement' if option1 == '1' else 'transaction_details'
        
        # 準備首筆記錄資料
        header_data = {}
        
        # 生成模擬明細資料
        detail_records = self.formatter.get_mock_data(format_name, request_data)
        
        # 生成完整檔案內容
        return self.formatter.generate_file_content(format_name, header_data, detail_records, request_data)
    
    def _generate_error_file(self, request_data: Dict[str, Any], error_message: str) -> Optional[str]:
        """生成錯誤XML檔案"""
        try:
            # 取得TDCC命名參數
            participant_code = request_data.get('brk_cod', '9800')
            transaction_code = '165'
            stock_no = request_data.get('stock_no', '999999')
            option1 = request_data.get('option1', '1')
            option2 = request_data.get('option2', '1')
            options = [stock_no, option1, option2] if stock_no != '999999' else [option1, option2]
            sequence = TDCCNamingUtils.parse_sequence_number(request_data)
            
            # 確保目錄存在
            output_dir = "./data/files"
            os.makedirs(output_dir, exist_ok=True)
            
            # 生成錯誤XML檔案
            xml_filename = TDCCNamingUtils.generate_failure_filename(
                participant_code, transaction_code, options, sequence
            )
            xml_file_path = os.path.join(output_dir, xml_filename)
            
            # 生成錯誤XML內容
            xml_content = TDCCNamingUtils.generate_error_xml_content(error_message, transaction_code)
            
            with open(xml_file_path, 'w', encoding='utf-8') as f:
                f.write(xml_content)
            
            logger.error(f"FPC165錯誤檔案已生成: {xml_file_path}")
            return xml_file_path
            
        except Exception as e:
            logger.error(f"FPC165錯誤檔案生成失敗: {str(e)}")
            return None