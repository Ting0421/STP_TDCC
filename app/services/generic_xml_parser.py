from typing import Dict, Any, Optional
from loguru import logger
from lxml import etree
from app.services.xml_template_manager import XMLTemplateManager
from app.models.xml_models import BlueStarHeader, FPC165Request, FPC167Request, FPC180Request


class GenericXMLParser:
    """通用XML解析器，使用模板驅動的方式解析不同的FPC請求"""
    
    def __init__(self):
        self.template_manager = XMLTemplateManager()
        self.namespace = "http://www.cedar.com.tw/bluestar/"
    
    def parse_xml(self, xml_content: str) -> Dict[str, Any]:
        """解析XML內容並返回對應的請求物件"""
        try:
            root = etree.fromstring(xml_content.encode('utf-8'))
            
            # 首先識別業務訊息代碼
            function_code = self._identify_function_code(root)
            if not function_code:
                raise ValueError("無法識別業務訊息代碼")
            
            logger.info(f"識別到業務訊息代碼: {function_code}")
            
            # 使用模板解析XML
            parsed_data = self.template_manager.parse_xml_with_template(xml_content, function_code)
            if not parsed_data:
                raise ValueError(f"無法解析XML，功能代碼: {function_code}")
            
            # 根據功能代碼創建對應的請求物件
            return self._create_request_object(function_code, parsed_data)
            
        except Exception as e:
            logger.error(f"XML解析錯誤: {str(e)}")
            raise
    
    def _identify_function_code(self, root) -> Optional[str]:
        """識別業務訊息代碼"""
        # 嘗試不同的標籤名稱和位置
        possible_paths = [
            './/AUTOFTPFUN',
            './/AutoFtpFun', 
            './/autoftpfun',
            './/Header/AUTOFTPFUN',
            './/Header/AutoFtpFun',
            './/Header/autoftpfun'
        ]
        
        for path in possible_paths:
            element = root.find(path)
            if element is not None and element.text:
                return element.text.strip()
        
        return None
    
    def _create_request_object(self, function_code: str, parsed_data: Dict[str, Any]) -> Dict[str, Any]:
        """根據功能代碼創建對應的請求物件"""
        # 創建通用header
        header = BlueStarHeader(
            msg_name='Auto_FTP',
            xmlns='http://www.cedar.com.tw/bluestar/',
            rq_uid='',
            app='XML'
        )
        
        # 根據功能代碼選擇對應的模型
        if function_code == "165F_FTP":
            request = FPC165Request(
                header=header,
                autoftpfun=function_code,
                tx_cod=parsed_data.get('tx_cod', '165'),
                brk_cod=parsed_data.get('brk_cod', ''),
                broker_no_len=parsed_data.get('broker_no_len', '04'),
                broker_no=parsed_data.get('broker_no', ''),
                stock_no_len=parsed_data.get('stock_no_len', '06'),
                stock_no=parsed_data.get('stock_no', '999999'),
                option1_len=parsed_data.get('option1_len', '01'),
                option1=parsed_data.get('option1', '0'),
                file_no=parsed_data.get('file_no', '000000')
            )
            
        elif function_code == "167F_FTP":
            request = FPC167Request(
                header=header,
                autoftpfun=function_code,
                tx_cod=parsed_data.get('tx_cod', '167'),
                brk_cod=parsed_data.get('brk_cod', ''),
                broker_no_len=parsed_data.get('broker_no_len', '04'),
                broker_no=parsed_data.get('broker_no', ''),
                stock_no_len=parsed_data.get('stock_no_len', '06'),
                stock_no=parsed_data.get('stock_no', '999999'),
                option1_len=parsed_data.get('option1_len', '01'),
                option1=parsed_data.get('option1', '0'),
                option2_len=parsed_data.get('option2_len', '01'),
                option2=parsed_data.get('option2', '0'),
                file_no=parsed_data.get('file_no', '000000')
            )
            
        elif function_code == "180F_FTP":
            request = FPC180Request(
                header=header,
                autoftpfun=function_code,
                tx_cod=parsed_data.get('tx_cod', '180'),
                brk_cod=parsed_data.get('brk_cod', '1480'),
                broker_no_len=parsed_data.get('broker_no_len', '04'),
                broker_no=parsed_data.get('broker_no', '001'),
                stock_no_len=parsed_data.get('stock_no_len', '06'),
                stock_no=parsed_data.get('stock_no', '999999'),
                option1_len=parsed_data.get('option1_len', '01'),
                option1=parsed_data.get('option1', '0'),
                option2_len=parsed_data.get('option2_len', '01'),
                option2=parsed_data.get('option2', '0'),
                file_no=parsed_data.get('file_no', '000000')
            )
        else:
            raise ValueError(f"不支援的業務訊息代碼: {function_code}")
        
        return request.__dict__
    
    def get_supported_functions(self) -> List[str]:
        """取得所有支援的業務功能"""
        return self.template_manager.get_supported_functions()