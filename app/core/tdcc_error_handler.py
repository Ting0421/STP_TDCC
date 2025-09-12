from enum import Enum
from typing import Optional

from loguru import logger
from app.core.soap_template_manager import TDCCResponseBuilder


class TDCCErrorType(Enum):
    """TDCC 錯誤類型定義"""
    FIELD_VALIDATION_ERROR = "field_validation"    # 訊息回覆-失敗 (ERRORMSG)
    BUSINESS_LOGIC_ERROR = "business_logic"        # 訊息回覆-檢核失敗 (StatusCode/StatusDesc)


class TDCCErrorHandler:
    """TDCC 錯誤處理統一管理器
    
    使用模板系統，完全消除硬編碼
    符合 Linus 原則：數據結構決定程式結構
    """
    
    def __init__(self):
        self.response_builder = TDCCResponseBuilder()
    
    @classmethod
    def create_error_response(
        cls,
        error_type: TDCCErrorType,
        msg_name: str,
        message: str,
        rq_uid: Optional[str] = None
    ) -> str:
        """統一錯誤回應生成入口
        
        消除特殊情況：所有錯誤都通過這個函數處理
        """
        logger.error(f"TDCC錯誤: 類型={error_type.value}, 功能={msg_name}, 訊息={message}")
        
        handler = cls()
        
        if error_type == TDCCErrorType.FIELD_VALIDATION_ERROR:
            return handler.response_builder.build_field_validation_error(
                msg_name, message, rq_uid
            )
        elif error_type == TDCCErrorType.BUSINESS_LOGIC_ERROR:
            return handler.response_builder.build_business_logic_error(
                msg_name, message, rq_uid
            )
        else:
            # 預設為業務邏輯錯誤
            return handler.response_builder.build_business_logic_error(
                msg_name, f"未知錯誤類型: {message}", rq_uid
            )
    
    @classmethod
    def create_success_response(
        cls,
        msg_name: str,
        rq_uid: Optional[str] = None,
        exe_brk_cod: str = "1480",
        tx_cod: str = "165",
        success_message: str = "Success"
    ) -> str:
        """生成成功回應"""
        handler = cls()
        return handler.response_builder.build_success_response(
            msg_name, rq_uid, exe_brk_cod, tx_cod, success_message
        )
    
    @classmethod
    def wrap_in_soap_envelope(cls, xml_content: str) -> str:
        """將 XML 內容包裝到 SOAP envelope 中"""
        handler = cls()
        return handler.response_builder.wrap_xml_in_soap(xml_content)