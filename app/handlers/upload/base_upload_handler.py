from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any, Dict, Optional

from loguru import logger

from app.models.xml_models import APIResponse
from app.services.upload_xml_template_manager import UploadXMLTemplateManager
from app.utils.timezone import get_current_time


class BaseUploadHandler(ABC):
    """Upload功能的基礎處理器類別"""
    
    def __init__(self):
        self.function_code = ""  # 子類別需要設定功能代碼
        self.template_manager = UploadXMLTemplateManager()
        
    @abstractmethod
    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """
        驗證請求資料
        Returns: (is_valid, error_message)
        """
        pass
    
    @abstractmethod
    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """
        處理上傳邏輯
        Returns: (is_success, result_message)
        """
        pass
    
    def handle_request(self, request_data: Dict[str, Any]) -> APIResponse:
        """處理Upload請求的主要入口"""
        try:
            logger.info(f"開始處理Upload請求: {self.function_code}")
            
            # 驗證請求
            is_valid, validation_message = self.validate_request(request_data)
            if not is_valid:
                logger.warning(f"請求驗證失敗: {validation_message}")
                return self._create_failure_response(
                    request_data, validation_message
                )
            
            # 處理上傳
            is_success, process_message = self.process_upload(request_data)
            
            if is_success:
                logger.info(f"Upload處理成功: {process_message}")
                return self._create_success_response(request_data, process_message)
            else:
                logger.error(f"Upload處理失敗: {process_message}")
                return self._create_failure_response(request_data, process_message)
                
        except Exception as e:
            error_msg = f"Upload處理過程中發生錯誤: {str(e)}"
            logger.error(error_msg)
            return self._create_failure_response(request_data, error_msg)
    
    def _create_success_response(self, request_data: Dict[str, Any], message: str) -> APIResponse:
        """創建成功回覆"""
        current_time = get_current_time()
        
        # 生成標準成功回覆XML
        success_xml = self._generate_success_xml(request_data, current_time)
        
        return APIResponse(
            success=True,
            message=message,
            data={
                "response_xml": success_xml,
                "function_code": self.function_code
            }
        )
    
    def _create_failure_response(self, request_data: Dict[str, Any], error_message: str) -> APIResponse:
        """創建失敗回覆"""
        current_time = get_current_time()
        
        # 生成標準失敗回覆XML  
        failure_xml = self._generate_failure_xml(request_data, error_message, current_time)
        
        return APIResponse(
            success=False,
            message=error_message,
            data={
                "response_xml": failure_xml,
                "function_code": self.function_code
            }
        )
    
    def _generate_success_xml(self, request_data: Dict[str, Any], current_time: datetime) -> str:
        """生成成功回覆XML"""
        rq_uid = request_data.get("header", {}).get("rq_uid", "")
        exe_brk_cod = request_data.get("ExeBrkCod", request_data.get("BrkCod", ""))
        tx_cod = request_data.get("TxCod", self.function_code)
        
        # 生成交易序號: ddHHmmss + "0"
        txn_seq_no = current_time.strftime("%d%H%M%S") + "0"
        
        # 生成22位Filler (可指定為任意數字)
        filler = "0" * 22
        
        # 從模板取得成功訊息
        success_message = self.template_manager.get_success_message(self.function_code)
        
        success_xml = f'''<BlueStar MsgName="{self.function_code}" xmlns="http://www.cedar.com.tw/bluestar/" RqUid="{rq_uid}" Status="0">
    <FMH>00</FMH>
    <PTION>00</PTION>
    <devicecode>A1</devicecode>
    <TxnStatus>0</TxnStatus>
    <Filler>{filler}</Filler>
    <Date>{current_time.strftime("%y%m%d")}</Date>
    <Time>{current_time.strftime("%H%M%S")}</Time>
    <ExeBrkCod>{exe_brk_cod}</ExeBrkCod>
    <TxnSeqNo>{txn_seq_no}</TxnSeqNo>
    <TxCod>{tx_cod}</TxCod>
    <StkCod>000001</StkCod>
    <OpMsg>{success_message}</OpMsg>
</BlueStar>'''
        
        return success_xml
    
    def _generate_failure_xml(self, request_data: Dict[str, Any], error_message: str, current_time: datetime) -> str:
        """生成失敗回覆XML"""
        rq_uid = request_data.get("header", {}).get("rq_uid", "")
        
        # 從模板取得錯誤訊息格式
        formatted_error = self.template_manager.get_error_message(self.function_code, error_message)
        
        # 確保錯誤訊息不超過40位
        error_msg = formatted_error[:40] if len(formatted_error) > 40 else formatted_error
        
        # 生成22位Filler
        filler = "0" * 22
        
        failure_xml = f'''<BlueStar MsgName="{self.function_code}" xmlns="http://www.cedar.com.tw/bluestar/" RqUid="{rq_uid}" Status="1">
    <FMH>00</FMH>
    <PTION>00</PTION>
    <devicecode>A1</devicecode>
    <TxnStatus>1</TxnStatus>
    <Filler>{filler}</Filler>
    <Date>{current_time.strftime("%y%m%d")}</Date>
    <Time>{current_time.strftime("%H%M%S")}</Time>
    <ERRORMSG>{error_msg}</ERRORMSG>
</BlueStar>'''
        
        return failure_xml
    
    def _validate_required_fields(self, request_data: Dict[str, Any], required_fields: list = None) -> tuple[bool, str]:
        """驗證必要欄位"""
        # 如果沒有提供required_fields，從模板取得
        if required_fields is None:
            required_fields = self.template_manager.get_required_fields(self.function_code)
        
        missing_fields = []
        
        for field in required_fields:
            if field not in request_data or not request_data[field]:
                missing_fields.append(field)
        
        if missing_fields:
            return False, f"缺少必要欄位: {', '.join(missing_fields)}"
        
        return True, ""
    
    def _validate_field_format(self, request_data: Dict[str, Any], field_name: str, pattern: str) -> tuple[bool, str]:
        """驗證欄位格式"""
        import re
        
        if field_name not in request_data:
            return True, ""  # 如果欄位不存在，跳過格式驗證
            
        value = request_data[field_name]
        if not re.match(pattern, value):
            return False, f"欄位 {field_name} 格式錯誤: {value}"
        
        return True, ""
    
    def _validate_conditional_fields(self, request_data: Dict[str, Any], condition_field: str, 
                                   condition_value: str, required_fields: list) -> tuple[bool, str]:
        """條件性欄位驗證"""
        if request_data.get(condition_field) == condition_value:
            return self._validate_required_fields(request_data, required_fields)
        return True, ""
    
    def _validate_using_template(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """使用模板進行完整驗證"""
        # 1. 驗證必要欄位
        is_valid, error_msg = self._validate_required_fields(request_data)
        if not is_valid:
            return False, error_msg
        
        # 2. 驗證特殊格式規則
        validation_rules = self.template_manager.get_validation_rules(self.function_code)
        special_validations = validation_rules.get("special_validations", [])
        
        for validation in special_validations:
            field_name = validation.get("field")
            if field_name in request_data:
                is_valid, error_msg = self.template_manager.validate_field_format(
                    self.function_code, field_name, request_data[field_name]
                )
                if not is_valid:
                    return False, error_msg
        
        # 3. 驗證條件性規則
        is_valid, error_msg = self.template_manager.validate_conditional_rules(
            self.function_code, request_data
        )
        if not is_valid:
            return False, error_msg
        
        return True, ""
    
    def _get_template_defaults(self) -> Dict[str, str]:
        """取得模板預設值"""
        return self.template_manager.get_default_values(self.function_code)