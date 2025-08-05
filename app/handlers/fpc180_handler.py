import os
from typing import Dict, Any, Optional
from app.handlers.base_handler import BaseHandler
from app.models.xml_models import APIResponse, FPC180Request
from app.utils.timezone import get_current_time, format_display_datetime, get_date_string
from app.utils.tdcc_naming import TDCCNamingUtils
from app.formats.config_driven_formatter import ConfigDrivenFormatter
from loguru import logger


class FPC180Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        config_path = "./config/formats/fpc180_formats.yaml"
        self.formatter = ConfigDrivenFormatter(config_path)
    
    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 解析FPC180請求
            fpc180_request = FPC180Request(**request_data)
            
            # 模擬生成證券轉撥收檔資料
            response_file = self.generate_response_file(request_data)
            
            # 根據Option1決定訊息
            option1 = fpc180_request.option1
            market_type = self._get_market_type_name(option1)
            
            return APIResponse(
                success=True,
                message=f"FPC180{market_type}證券轉撥收檔處理完成",
                data={
                    "tx_cod": fpc180_request.tx_cod,
                    "brk_cod": fpc180_request.brk_cod,
                    "broker_no": fpc180_request.broker_no,
                    "stock_no": fpc180_request.stock_no,
                    "option1": fpc180_request.option1,
                    "option2": fpc180_request.option2,
                    "market_type": market_type,
                    "processed_time": get_current_time().isoformat()
                },
                file_path=response_file
            )
            
        except Exception as e:
            logger.error(f"FPC180處理失敗: {str(e)}")
            return APIResponse(
                success=False,
                message=f"FPC180處理失敗: {str(e)}"
            )
    
    def _get_market_type_name(self, option1: str) -> str:
        """根據Option1取得市場類型名稱"""
        type_mapping = {
            "0": "上市",
            "1": "上櫃"
        }
        return type_mapping.get(option1, f"未知市場({option1})")
    
    def _get_format_name(self, option1: str) -> str:
        """根據Option1取得格式名稱"""
        format_mapping = {
            "0": "listed",
            "1": "otc"
        }
        return format_mapping.get(option1, "listed")
    
    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        try:
            # 取得TDCC命名參數
            participant_code = request_data.get('brk_cod', '9800')
            transaction_code = '180'
            stock_no = request_data.get('stock_no', '999999')
            option1 = request_data.get('option1', '0')
            # FPC180只有option1，沒有option2
            options = [stock_no, option1] if stock_no != '999999' else [option1]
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
                logger.info(f"FPC180回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("ZIP檔案創建失敗")
                return None
            
        except Exception as e:
            logger.error(f"FPC180檔案生成失敗: {str(e)}")
            # 生成錯誤XML檔案
            return self._generate_error_file(request_data, str(e))
    
    def _generate_tdcc_format(self, request_data: Dict[str, Any]) -> str:
        """使用配置驅動格式化器生成檔案內容"""
        
        # 根據Option1決定格式
        option1 = request_data.get('option1', '0')
        format_name = self._get_format_name(option1)
        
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
            transaction_code = '180'
            stock_no = request_data.get('stock_no', '999999')
            option1 = request_data.get('option1', '0')
            # FPC180只有option1，沒有option2
            options = [stock_no, option1] if stock_no != '999999' else [option1]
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
            
            logger.error(f"FPC180錯誤檔案已生成: {xml_file_path}")
            return xml_file_path
            
        except Exception as e:
            logger.error(f"FPC180錯誤檔案生成失敗: {str(e)}")
            return None