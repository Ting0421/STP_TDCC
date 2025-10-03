from datetime import datetime
from typing import Dict, Optional
from uuid import uuid4

from loguru import logger


class SOAPTemplateManager:
    """SOAP 模板管理器
    
    消除硬編碼：所有 SOAP 和 XML 模板統一管理
    根據 Linus 原則：數據結構決定代碼結構
    """
    
    def __init__(self):
        self.soap_envelope_template = '''<?xml version="1.0" encoding="utf-8"?>
<soap:Envelope xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
    <soap:Body>
        <SubmitXmlSyncResponse xmlns="http://www.cedar.com.tw/bluestar/">
            {content}
        </SubmitXmlSyncResponse>
    </soap:Body>
</soap:Envelope>'''
        
        # TDCC 回應的基本結構
        self.bluestar_base_template = '''<BlueStar MsgName="{msg_name}"
          xmlns="http://www.cedar.com.tw/bluestar/"
          RqUid="{rq_uid}"
          Status="{status}">
{fields}
</BlueStar>'''
    
    def generate_soap_response(self, bluestar_xml: str) -> str:
        """將 BlueStar XML 包裝成 SOAP 回應"""
        return self.soap_envelope_template.format(content=bluestar_xml)
    
    def generate_bluestar_xml(
        self,
        msg_name: str,
        fields: Dict[str, str],
        rq_uid: Optional[str] = None,
        status: str = "0"
    ) -> str:
        """生成 BlueStar XML"""
        if not rq_uid:
            rq_uid = str(uuid4())
        
        # 將欄位字典轉換為 XML 標籤
        field_xml_parts = []
        for key, value in fields.items():
            field_xml_parts.append(f"    <{key}>{value}</{key}>")
        
        fields_xml = "\n".join(field_xml_parts)
        
        return self.bluestar_base_template.format(
            msg_name=msg_name,
            rq_uid=rq_uid,
            status=status,
            fields=fields_xml
        )


class TDCCResponseTemplates:
    """TDCC 回應模板定義
    
    將所有回應格式的欄位定義集中管理
    """
    
    @staticmethod
    def get_success_fields(
        exe_brk_cod: str = "1480",
        tx_cod: str = "165",
        success_message: str = "Success"
    ) -> Dict[str, str]:
        """成功回應欄位"""
        current_date = datetime.now().strftime("%y%m%d")
        current_time = datetime.now().strftime("%H%M%S")
        txn_seq_no = datetime.now().strftime("%d%H%M%S") + "0"
        
        return {
            "FMH": "00",
            "PTION": "00",
            "devicecode": "A1",
            "TxnStatus": "0",
            "Filler": "0" * 22,
            "Date": current_date,
            "Time": current_time,
            "ExeBrkCod": exe_brk_cod,
            "TxnSeqNo": txn_seq_no,
            "TxCod": tx_cod,
            "StkCod": "000001",
            "OpMsg": success_message[:20].ljust(20)
        }
    
    @staticmethod
    def get_field_validation_error_fields(error_message: str) -> Dict[str, str]:
        """欄位驗證錯誤回應欄位（訊息回覆-失敗）"""
        current_date = datetime.now().strftime("%y%m%d")
        current_time = datetime.now().strftime("%H%M%S")
        
        return {
            "FMH": "XX",
            "PTION": "XX",
            "devicecode": "XX",
            "TxnStatus": "1",
            "Filler": "X" * 22,
            "Date": current_date,
            "Time": current_time,
            "ERRORMSG": error_message[:40].ljust(40)
        }
    
    @staticmethod
    def get_business_logic_error_fields(
        status_desc: str,
        status_code: Optional[str] = None
    ) -> Dict[str, str]:
        """業務邏輯錯誤回應欄位（訊息回覆-檢核失敗）"""
        if not status_code:
            from random import randint
            status_code = f"{randint(10000, 99999)}"
        
        return {
            "Serverity": "Error",
            "StatusCode": status_code,
            "StatusDesc": status_desc[:100].ljust(100)
        }


class TDCCResponseBuilder:
    """TDCC 回應建構器
    
    使用模板系統建構所有類型的 TDCC 回應
    完全消除硬編碼
    """
    
    def __init__(self):
        self.soap_manager = SOAPTemplateManager()
        self.templates = TDCCResponseTemplates()
    
    def build_success_response(
        self,
        msg_name: str,
        rq_uid: Optional[str] = None,
        exe_brk_cod: str = "1480",
        tx_cod: str = "165",
        success_message: str = "Success"
    ) -> str:
        """建構成功回應"""
        fields = self.templates.get_success_fields(exe_brk_cod, tx_cod, success_message)
        bluestar_xml = self.soap_manager.generate_bluestar_xml(msg_name, fields, rq_uid, "0")
        
        logger.info(f"建構成功回應: {msg_name}, 訊息: {success_message.strip()}")
        return self.soap_manager.generate_soap_response(bluestar_xml)
    
    def build_field_validation_error(
        self,
        msg_name: str,
        error_message: str,
        rq_uid: Optional[str] = None
    ) -> str:
        """建構欄位驗證錯誤回應"""
        fields = self.templates.get_field_validation_error_fields(error_message)
        bluestar_xml = self.soap_manager.generate_bluestar_xml(msg_name, fields, rq_uid, "1")
        
        logger.info(f"建構欄位驗證錯誤回應: {msg_name}, 錯誤: {error_message.strip()}")
        return self.soap_manager.generate_soap_response(bluestar_xml)
    
    def build_business_logic_error(
        self,
        msg_name: str,
        status_desc: str,
        rq_uid: Optional[str] = None,
        status_code: Optional[str] = None
    ) -> str:
        """建構業務邏輯錯誤回應"""
        fields = self.templates.get_business_logic_error_fields(status_desc, status_code)
        bluestar_xml = self.soap_manager.generate_bluestar_xml(msg_name, fields, rq_uid, "1")
        
        logger.info(f"建構業務邏輯錯誤回應: {msg_name}, 狀態: {status_desc.strip()}")
        return self.soap_manager.generate_soap_response(bluestar_xml)
    
    def wrap_xml_in_soap(self, xml_content: str) -> str:
        """將現有 XML 內容包裝成 SOAP 回應"""
        return self.soap_manager.generate_soap_response(xml_content)