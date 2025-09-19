from enum import Enum
from typing import Optional
from dataclasses import dataclass
from datetime import datetime

from loguru import logger
from app.core.soap_template_manager import TDCCResponseBuilder


class TDCCErrorCategory(Enum):
    """TDCC 錯誤分類 - 對應三種不同的回覆格式"""
    XML_VALIDATION_ERROR = "xml_validation"      # 交易訊息格式檢核回覆 (缺少/未知標籤)
    FIELD_VALIDATION_ERROR = "field_validation"  # 訊息回覆-失敗 (欄位內容錯誤)
    SYSTEM_ERROR = "system_error"                # 訊息回覆-檢核失敗 (系統錯誤)


class TDCCErrorType(Enum):
    """TDCC 錯誤類型定義 - 向後兼容"""
    FIELD_VALIDATION_ERROR = "field_validation"    # 訊息回覆-失敗 (ERRORMSG)
    BUSINESS_LOGIC_ERROR = "business_logic"        # 訊息回覆-檢核失敗 (StatusCode/StatusDesc)


@dataclass
class TDCCError:
    """統一的TDCC錯誤表示"""
    category: TDCCErrorCategory
    message: str
    function_code: str
    rq_uid: Optional[str] = None

    def to_response_xml(self) -> str:
        """根據錯誤類型生成對應的XML格式"""
        if self.category == TDCCErrorCategory.XML_VALIDATION_ERROR:
            return self._create_validation_response()
        elif self.category == TDCCErrorCategory.FIELD_VALIDATION_ERROR:
            return self._create_field_error_response()
        else:
            return self._create_system_error_response()

    def _create_validation_response(self) -> str:
        """交易訊息格式檢核回覆 - 只有StatusCode和Response欄位"""
        status_code = "1"  # 失敗
        response = f"XML validation failed. {self.message}"

        return f'''<BlueStar MsgName="{self.function_code}"
          xmlns="http://www.cedar.com.tw/bluestar/"
          RqUid="{self.rq_uid or ''}"
          Status="0">
    <StatusCode>{status_code}</StatusCode>
    <Response>{response}</Response>
</BlueStar>'''

    def _create_field_error_response(self) -> str:
        """訊息回覆-失敗 - 只生成BlueStar XML"""
        now = datetime.now()
        date_str = now.strftime("%y%m%d")
        time_str = now.strftime("%H%M%S")

        return f'''<BlueStar MsgName="{self.function_code}"
          xmlns="http://www.cedar.com.tw/bluestar/"
          RqUid="{self.rq_uid or ''}"
          Status="0">
    <FMH>XX</FMH>
    <PTION>XX</PTION>
    <devicecode>XX</devicecode>
    <TxnStatus>1</TxnStatus>
    <Filler>{'X' * 22}</Filler>
    <Date>{date_str}</Date>
    <Time>{time_str}</Time>
    <ERRORMSG>{self.message[:40]}</ERRORMSG>
</BlueStar>'''

    def _create_system_error_response(self) -> str:
        """訊息回覆-檢核失敗 - 只生成BlueStar XML"""
        import random
        status_code = f"{random.randint(10000, 99999)}"

        return f'''<BlueStar MsgName="{self.function_code}"
          xmlns="http://www.cedar.com.tw/bluestar/"
          RqUid="{self.rq_uid or ''}"
          Status="0">
    <Serverity>Error</Serverity>
    <StatusCode>{status_code}</StatusCode>
    <StatusDesc>{self.message[:100]}</StatusDesc>
</BlueStar>'''


class TDCCErrorHandler:
    """TDCC 錯誤處理統一管理器 - 基於新的三種錯誤分類"""

    def __init__(self):
        self.response_builder = TDCCResponseBuilder()

    @staticmethod
    def handle_missing_tag(tag_name: str, function_code: str, rq_uid: Optional[str] = None) -> TDCCError:
        """處理缺少標籤錯誤 → XML驗證錯誤"""
        return TDCCError(
            category=TDCCErrorCategory.XML_VALIDATION_ERROR,
            message=f"Missing required tag: {tag_name}",
            function_code=function_code,
            rq_uid=rq_uid
        )

    @staticmethod
    def handle_invalid_tag(tag_name: str, function_code: str, rq_uid: Optional[str] = None) -> TDCCError:
        """處理未知標籤錯誤 → XML驗證錯誤"""
        return TDCCError(
            category=TDCCErrorCategory.XML_VALIDATION_ERROR,
            message=f"Unknown tag: {tag_name}",
            function_code=function_code,
            rq_uid=rq_uid
        )

    @staticmethod
    def handle_field_validation(field_name: str, error: str, function_code: str, rq_uid: Optional[str] = None) -> TDCCError:
        """處理欄位驗證錯誤 → 欄位驗證錯誤"""
        return TDCCError(
            category=TDCCErrorCategory.FIELD_VALIDATION_ERROR,
            message=f"Field {field_name}: {error}",
            function_code=function_code,
            rq_uid=rq_uid
        )

    @staticmethod
    def handle_system_error(error: str, function_code: str, rq_uid: Optional[str] = None) -> TDCCError:
        """處理系統錯誤 → 系統錯誤"""
        return TDCCError(
            category=TDCCErrorCategory.SYSTEM_ERROR,
            message=error,
            function_code=function_code,
            rq_uid=rq_uid
        )

    # 向後兼容的舊方法
    @classmethod
    def create_error_response(
        cls,
        error_type: TDCCErrorType,
        msg_name: str,
        message: str,
        rq_uid: Optional[str] = None
    ) -> str:
        """向後兼容的錯誤回應生成"""
        logger.warning("使用舊版錯誤處理API，建議更新到新版")

        # 映射舊錯誤類型到新分類
        if error_type == TDCCErrorType.FIELD_VALIDATION_ERROR:
            error = TDCCError(
                category=TDCCErrorCategory.FIELD_VALIDATION_ERROR,
                message=message,
                function_code=msg_name,
                rq_uid=rq_uid
            )
        else:  # BUSINESS_LOGIC_ERROR
            error = TDCCError(
                category=TDCCErrorCategory.SYSTEM_ERROR,
                message=message,
                function_code=msg_name,
                rq_uid=rq_uid
            )

        return error.to_response_xml()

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