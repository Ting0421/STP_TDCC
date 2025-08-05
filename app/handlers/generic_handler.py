import os
from typing import Dict, Any, Optional
from app.handlers.base_handler import BaseHandler
from app.models.xml_models import APIResponse
from app.utils.timezone import get_current_time
from app.utils.tdcc_naming import TDCCNamingUtils
from app.formats.config_driven_formatter import ConfigDrivenFormatter
from app.services.xml_template_manager import XMLTemplateManager
from loguru import logger


class GenericHandler(BaseHandler):
    """通用處理器，使用模板驅動的方式處理不同的FPC請求"""
    
    def __init__(self, function_code: str):
        super().__init__()
        self.function_code = function_code
        self.transaction_code = function_code.replace("F_FTP", "")
        self.template_manager = XMLTemplateManager()
        
        # 載入對應的格式配置
        template = self.template_manager.load_template(function_code)
        if template:
            format_config_path = template.get('format_config_reference', {}).get('path')
            if format_config_path and os.path.exists(format_config_path):
                self.formatter = ConfigDrivenFormatter(format_config_path)
            else:
                logger.warning(f"格式配置檔案不存在: {format_config_path}")
                self.formatter = None
        else:
            logger.warning(f"無法載入模板: {function_code}")
            self.formatter = None
    
    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        """處理請求"""
        try:
            option1 = request_data.get('option1', '0')
            
            # 生成回應檔案
            response_file = self.generate_response_file(request_data)
            
            # 取得回應訊息
            message = self.template_manager.get_response_message(self.function_code, option1, True)
            
            return APIResponse(
                success=True,
                message=message,
                data={
                    "tx_cod": request_data.get('tx_cod'),
                    "brk_cod": request_data.get('brk_cod'),
                    "broker_no": request_data.get('broker_no'),
                    "stock_no": request_data.get('stock_no'),
                    "option1": option1,
                    "processed_time": get_current_time().isoformat()
                },
                file_path=response_file
            )
            
        except Exception as e:
            logger.error(f"{self.function_code}處理失敗: {str(e)}")
            error_message = self.template_manager.get_response_message(
                self.function_code, request_data.get('option1', '0'), False, str(e)
            )
            return APIResponse(
                success=False,
                message=error_message
            )
    
    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        """生成回應檔案"""
        try:
            if not self.formatter:
                raise ValueError(f"格式化器未初始化: {self.function_code}")
            
            # 取得檔案命名配置
            naming_config = self.template_manager.get_file_naming_config(self.function_code)
            
            # 取得TDCC命名參數
            participant_code = request_data.get('brk_cod', '9800')
            stock_no = request_data.get('stock_no', '999999')
            option1 = request_data.get('option1', '0')
            sequence = TDCCNamingUtils.parse_sequence_number(request_data)
            
            # 根據模板配置決定options
            option2 = request_data.get('option2', '0')
            
            if stock_no == '999999':
                # 當stock_no為999999時使用options_when_all_stocks
                option_names = naming_config.get('options_when_all_stocks', ['option1', 'option2'])
            else:
                # 否則使用options_included  
                option_names = naming_config.get('options_included', ['stock_no', 'option1', 'option2'])
            
            # 建立options列表
            options = []
            for option_name in option_names:
                if option_name == 'stock_no':
                    options.append(stock_no)
                elif option_name == 'option1':
                    options.append(option1)
                elif option_name == 'option2':
                    options.append(option2)
            
            # 確保目錄存在
            output_dir = "./data/files"
            os.makedirs(output_dir, exist_ok=True)
            
            # 生成臨時TXT檔案
            txt_filename = TDCCNamingUtils.generate_temp_txt_filename(
                participant_code, self.transaction_code, options, sequence
            )
            txt_file_path = os.path.join(output_dir, txt_filename)
            
            # 生成格式化內容
            content = self._generate_formatted_content(request_data)
            
            with open(txt_file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            
            # 生成ZIP檔案
            zip_filename = TDCCNamingUtils.generate_success_filename(
                participant_code, self.transaction_code, options, sequence
            )
            zip_file_path = os.path.join(output_dir, zip_filename)
            
            if TDCCNamingUtils.create_zip_from_txt(txt_file_path, zip_file_path):
                # 刪除臨時TXT檔案
                os.remove(txt_file_path)
                logger.info(f"{self.function_code}回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("ZIP檔案創建失敗")
                return self._generate_error_file(request_data, "ZIP檔案創建失敗")
            
        except Exception as e:
            logger.error(f"{self.function_code}檔案生成失敗: {str(e)}")
            return self._generate_error_file(request_data, str(e))
    
    def _generate_formatted_content(self, request_data: Dict[str, Any]) -> str:
        """生成格式化內容"""
        # 取得格式名稱
        option1 = request_data.get('option1', '0')
        format_name = self.template_manager.get_format_mapping(self.function_code, option1)
        
        if not format_name:
            raise ValueError(f"無法取得格式對應: {self.function_code}, option1={option1}")
        
        # 準備首筆記錄資料
        header_data = {}
        
        # 生成模擬明細資料
        detail_records = self.formatter.get_mock_data(format_name, request_data)
        
        # 生成完整檔案內容
        return self.formatter.generate_file_content(format_name, header_data, detail_records, request_data)
    
    def _generate_error_file(self, request_data: Dict[str, Any], error_message: str) -> Optional[str]:
        """生成錯誤XML檔案"""
        try:
            # 取得檔案命名配置
            naming_config = self.template_manager.get_file_naming_config(self.function_code)
            
            # 取得TDCC命名參數
            participant_code = request_data.get('brk_cod', '9800')
            stock_no = request_data.get('stock_no', '999999')
            option1 = request_data.get('option1', '0')
            sequence = TDCCNamingUtils.parse_sequence_number(request_data)
            
            # 根據模板配置決定options
            option2 = request_data.get('option2', '0')
            
            if stock_no == '999999':
                # 當stock_no為999999時使用options_when_all_stocks
                option_names = naming_config.get('options_when_all_stocks', ['option1', 'option2'])
            else:
                # 否則使用options_included  
                option_names = naming_config.get('options_included', ['stock_no', 'option1', 'option2'])
            
            # 建立options列表
            options = []
            for option_name in option_names:
                if option_name == 'stock_no':
                    options.append(stock_no)
                elif option_name == 'option1':
                    options.append(option1)
                elif option_name == 'option2':
                    options.append(option2)
            
            # 確保目錄存在
            output_dir = "./data/files"
            os.makedirs(output_dir, exist_ok=True)
            
            # 生成錯誤XML檔案
            xml_filename = TDCCNamingUtils.generate_failure_filename(
                participant_code, self.transaction_code, options, sequence
            )
            xml_file_path = os.path.join(output_dir, xml_filename)
            
            # 生成錯誤XML內容
            xml_content = TDCCNamingUtils.generate_error_xml_content(error_message, self.transaction_code)
            
            with open(xml_file_path, 'w', encoding='utf-8') as f:
                f.write(xml_content)
            
            logger.error(f"{self.function_code}錯誤檔案已生成: {xml_file_path}")
            return xml_file_path
            
        except Exception as e:
            logger.error(f"{self.function_code}錯誤檔案生成失敗: {str(e)}")
            return None