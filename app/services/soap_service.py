from xml.etree import ElementTree as ET
from typing import Dict, Any, Optional
from loguru import logger
from datetime import datetime
import base64


class SOAPService:
    def __init__(self):
        self.soap_ns = "http://schemas.xmlsoap.org/soap/envelope/"
        self.bluestar_ns = "http://www.cedar.com.tw/bluestar/"
    
    def parse_soap_request(self, soap_content: str) -> Dict[str, Any]:
        """解析SOAP請求並提取內部的XML內容"""
        try:
            logger.info(f"接收到SOAP請求: {soap_content[:500]}...")
            
            # 解析SOAP封包
            root = ET.fromstring(soap_content)
            
            # 定義命名空間
            namespaces = {
                'soap': self.soap_ns,
                'bs': self.bluestar_ns
            }
            
            # 尋找SubmitXmlSync元素中的內容
            submit_element = root.find('.//bs:SubmitXmlSync', namespaces)
            if submit_element is None:
                # 嘗試不帶命名空間
                submit_element = root.find('.//SubmitXmlSync')
            
            if submit_element is None:
                raise ValueError("找不到SubmitXmlSync元素")
            
            # 提取內部的BlueStar XML
            xml_content = ""
            rq_uid = None
            
            for child in submit_element:
                xml_content = ET.tostring(child, encoding='unicode')
                # 嘗試提取RqUid屬性
                rq_uid = child.get('RqUid')
                break
            
            if not xml_content:
                # 如果沒有子元素，可能內容是文字
                xml_content = submit_element.text or ""
            
            logger.info(f"提取到的XML內容: {xml_content[:200]}...")
            logger.info(f"提取到的RqUid: {rq_uid}")
            
            return {
                "xml_content": xml_content,
                "rq_uid": rq_uid,
                "authentication": self._extract_auth(soap_content)
            }
            
        except Exception as e:
            logger.error(f"SOAP解析錯誤: {str(e)}")
            raise
    
    def _extract_auth(self, soap_content: str) -> Optional[Dict[str, str]]:
        """從HTTP headers中提取認證資訊（這將由FastAPI處理）"""
        return None
    
    def generate_soap_response(self, success: bool, message: str, data: Optional[Dict] = None, 
                             file_path: Optional[str] = None, rq_uid: Optional[str] = None) -> str:
        """生成符合TDCC規範的SOAP回應"""
        
        # 根據TDCC規範設定狀態碼
        status = "0" if success else "1"  # 0=連線正常, 1=錯誤
        status_code = "0" if success else "1001"  # 0=成功, 其他=錯誤代碼
        
        # 使用原始請求的UUID或生成新的
        if not rq_uid:
            import uuid
            rq_uid = str(uuid.uuid4())
        
        soap_response = f"""<?xml version="1.0" ?>
<soap:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
               xmlns:xsd="http://www.w3.org/2001/XMLSchema"
               xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
    <soap:Body>
        <SubmitXmlSyncResponse xmlns="http://www.cedar.com.tw/bluestar/">
            <BlueStar xmlns="http://www.cedar.com.tw/bluestar/"
                      RqUid="{rq_uid}"
                      Status="{status}">
                <StatusCode>{status_code}</StatusCode>
                <Response>{message}</Response>
            </BlueStar>
        </SubmitXmlSyncResponse>
    </soap:Body>
</soap:Envelope>"""
        
        return soap_response
    
    def validate_credentials(self, auth_header: Optional[str]) -> bool:
        """驗證Basic認證"""
        if not auth_header:
            return False
        
        try:
            # 解析 "Basic base64encoded"
            if not auth_header.startswith("Basic "):
                return False
            
            encoded = auth_header[6:]  # 移除 "Basic "
            decoded = base64.b64decode(encoded).decode('utf-8')
            username, password = decoded.split(':', 1)
            
            # 簡單的認證檢查（實際應用中應該更安全）
            valid_credentials = {
                "1480_fpcwebu8-t": "1480test",
                "tdcc_test": "test123",
                "tdcc": "tdcc123"
            }
            
            return valid_credentials.get(username) == password
            
        except Exception as e:
            logger.error(f"認證驗證錯誤: {str(e)}")
            return False