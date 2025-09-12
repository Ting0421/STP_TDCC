from typing import Dict, List, Set, Any, Optional
from lxml import etree
from loguru import logger

from app.core.tdcc_error_handler import TDCCErrorHandler, TDCCErrorType


class XMLFieldValidator:
    """XML 欄位驗證器
    
    檢查未定義欄位、缺少欄位等驗證問題
    根據 Linus 原則：消除所有特殊情況的處理
    """
    
    @staticmethod
    def get_all_xml_tags(xml_content: str) -> Set[str]:
        """提取 XML 中所有標籤名稱"""
        try:
            root = etree.fromstring(xml_content.encode("utf-8"))
            tags = set()
            
            # 遞迴提取所有標籤，忽略命名空間
            for element in root.iter():
                # 移除命名空間前綴，只保留標籤名
                tag_name = element.tag.split('}')[-1] if '}' in element.tag else element.tag
                tags.add(tag_name)
            
            # 移除根標籤和 SOAP 相關標籤
            soap_tags = {
                'BlueStar', 'Envelope', 'Body', 'SubmitXmlSync', 'SubmitXmlSyncResponse',
                'Header', 'soap', 'strXml', 'StrXml'
            }
            tags = tags - soap_tags
            
            logger.debug(f"提取到的 XML 標籤: {sorted(tags)}")
            return tags
            
        except Exception as e:
            logger.error(f"提取 XML 標籤失敗: {str(e)}")
            return set()
    
    @staticmethod
    def get_allowed_fields_for_function(function_code: str, template_manager) -> Set[str]:
        """取得指定功能代碼允許的欄位集合"""
        try:
            template = template_manager.load_template(function_code)
            if not template:
                logger.warning(f"無法載入模板: {function_code}")
                return set()
            
            allowed_fields = set()
            
            # 從模板的 field_mappings 中提取允許的欄位
            xml_parsing = template.get("xml_parsing", {})
            field_mappings = xml_parsing.get("field_mappings", {})
            
            # 處理通用欄位
            common_mappings = field_mappings.get("common", {})
            for field_name, tag_variants in common_mappings.items():
                if isinstance(tag_variants, list):
                    allowed_fields.update(tag_variants)
                else:
                    allowed_fields.add(tag_variants)
            
            # 處理其他區段的欄位
            for section_name, section_mappings in field_mappings.items():
                if section_name != "common" and isinstance(section_mappings, dict):
                    for field_name, tag_variants in section_mappings.items():
                        if isinstance(tag_variants, list):
                            allowed_fields.update(tag_variants)
                        else:
                            allowed_fields.add(tag_variants)
            
            # 加入基本的 header 欄位
            basic_fields = {
                'MsgName', 'RqUid', 'App', 'xmlns',
                'autoftpfun', 'TxCod', 'BrkCod', 'ExeBrkCod'
            }
            allowed_fields.update(basic_fields)
            
            logger.debug(f"功能 {function_code} 允許的欄位: {sorted(allowed_fields)}")
            return allowed_fields
            
        except Exception as e:
            logger.error(f"取得允許欄位失敗 {function_code}: {str(e)}")
            return set()
    
    @staticmethod
    def validate_xml_fields(
        xml_content: str,
        function_code: str,
        template_manager,
        msg_name: str = "",
        rq_uid: Optional[str] = None
    ) -> Optional[str]:
        """驗證 XML 欄位
        
        回傳:
        - None: 驗證通過
        - str: TDCC 錯誤回應 XML
        """
        try:
            # 提取 XML 中的所有標籤
            actual_fields = XMLFieldValidator.get_all_xml_tags(xml_content)
            
            # 取得允許的欄位集合
            allowed_fields = XMLFieldValidator.get_allowed_fields_for_function(
                function_code, template_manager
            )
            
            if not allowed_fields:
                error_msg = f"無法取得功能 {function_code} 的欄位定義"
                return TDCCErrorHandler.create_error_response(
                    TDCCErrorType.BUSINESS_LOGIC_ERROR,
                    msg_name or function_code,
                    error_msg,
                    rq_uid
                )
            
            # 檢查未定義欄位
            undefined_fields = actual_fields - allowed_fields
            
            if undefined_fields:
                # 按照規範，只報告第一個未定義欄位
                first_undefined = sorted(undefined_fields)[0]
                error_msg = f"未定義欄位 {first_undefined}"
                
                logger.warning(f"發現未定義欄位: {sorted(undefined_fields)}")
                return TDCCErrorHandler.create_error_response(
                    TDCCErrorType.FIELD_VALIDATION_ERROR,
                    msg_name or function_code,
                    error_msg,
                    rq_uid
                )
            
            # 檢查必要欄位是否缺失（由現有的模板管理器處理）
            logger.info(f"欄位驗證通過: {function_code}")
            return None
            
        except Exception as e:
            error_msg = f"欄位驗證錯誤: {str(e)}"
            logger.error(error_msg)
            return TDCCErrorHandler.create_error_response(
                TDCCErrorType.BUSINESS_LOGIC_ERROR,
                msg_name or function_code,
                error_msg,
                rq_uid
            )
    
    @staticmethod
    def validate_required_fields(
        parsed_data: Dict[str, Any],
        template: Dict[str, Any],
        msg_name: str = "",
        rq_uid: Optional[str] = None
    ) -> Optional[str]:
        """驗證必要欄位（從現有邏輯抽取出來）
        
        回傳:
        - None: 驗證通過  
        - str: TDCC 錯誤回應 XML
        """
        try:
            validation = template.get("xml_parsing", {}).get("validation", {})
            required_fields = validation.get("required_fields", [])
            
            for field in required_fields:
                if field not in parsed_data or not parsed_data[field]:
                    error_msg = f"缺少必要欄位 {field}"
                    logger.warning(error_msg)
                    return TDCCErrorHandler.create_error_response(
                        TDCCErrorType.FIELD_VALIDATION_ERROR,
                        msg_name,
                        error_msg,
                        rq_uid
                    )
            
            logger.debug("必要欄位驗證通過")
            return None
            
        except Exception as e:
            error_msg = f"必要欄位驗證錯誤: {str(e)}"
            logger.error(error_msg)
            return TDCCErrorHandler.create_error_response(
                TDCCErrorType.BUSINESS_LOGIC_ERROR,
                msg_name,
                error_msg,
                rq_uid
            )