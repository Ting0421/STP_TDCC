from typing import Dict, List, Set, Any, Optional
from lxml import etree
from loguru import logger

from app.core.tdcc_error_handler import TDCCErrorHandler, TDCCErrorType, TDCCErrorCategory, TDCCError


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
    def validate_complete_field_set(
        xml_content: str,
        function_code: str,
        template_manager,
        msg_name: str = "",
        rq_uid: Optional[str] = None
    ) -> Optional[TDCCError]:
        """完整的欄位集合驗證 - 檢查傳送欄位是否與模板定義完全相同

        檢查項目：
        1. 未定義欄位（超出定義）
        2. 缺少必要欄位

        回傳:
        - None: 驗證通過
        - TDCCError: TDCC 錯誤物件（XML_VALIDATION_ERROR）
        """
        try:
            # 載入模板取得必要欄位定義
            template = template_manager.load_template(function_code)
            if not template:
                return TDCCErrorHandler.handle_system_error(
                    f"無法載入模板: {function_code}",
                    msg_name or function_code,
                    rq_uid
                )

            # 取得模板中定義的必要欄位
            required_fields = template.get("fields_config", {}).get("required_fields", [])
            if not required_fields:
                return TDCCErrorHandler.handle_system_error(
                    f"模板 {function_code} 未定義 required_fields",
                    msg_name or function_code,
                    rq_uid
                )

            # 提取 XML 中的所有標籤（排除 SOAP 相關標籤）
            actual_fields = XMLFieldValidator.get_all_xml_tags(xml_content)

            # 取得模板中定義的所有允許欄位 (包括必要和可選欄位)
            allowed_fields = XMLFieldValidator.get_allowed_fields_for_function(function_code, template_manager)

            # 將 required_fields 轉換為集合以便比較
            required_fields_set = set(required_fields)

            # 檢查 1: 未定義欄位（實際欄位中有但模板中沒有允許的）
            undefined_fields = actual_fields - allowed_fields
            if undefined_fields:
                first_undefined = sorted(undefined_fields)[0]
                logger.warning(f"發現未定義欄位: {sorted(undefined_fields)}")
                return TDCCErrorHandler.handle_invalid_tag(
                    first_undefined,
                    msg_name or function_code,
                    rq_uid
                )

            # 建立欄位名稱映射（XML標籤 -> 模板欄位名稱）
            field_name_mapping = template_manager._get_field_name_mapping()

            # 將 XML 標籤映射回模板欄位名稱進行比較（用於檢查必要欄位）
            actual_template_fields = set()
            for xml_tag in actual_fields:
                # 反向映射：從 XML 標籤找到對應的模板欄位名稱
                for template_field, model_field in field_name_mapping.items():
                    if xml_tag.lower() == template_field.lower():
                        actual_template_fields.add(template_field)
                        break

            # 檢查 2: 缺少必要欄位（模板中有定義但實際欄位中沒有的）
            missing_fields = required_fields_set - actual_template_fields
            if missing_fields:
                first_missing = sorted(missing_fields)[0]
                logger.warning(f"缺少必要欄位: {sorted(missing_fields)}")
                return TDCCErrorHandler.handle_missing_tag(
                    first_missing,
                    msg_name or function_code,
                    rq_uid
                )

            # 全部檢查通過
            logger.info(f"欄位集合驗證通過: {function_code}")
            return None

        except Exception as e:
            # 驗證過程錯誤 → 系統錯誤
            error_msg = f"欄位集合驗證錯誤: {str(e)}"
            logger.error(error_msg)
            return TDCCErrorHandler.handle_system_error(
                error_msg,
                msg_name or function_code,
                rq_uid
            )

    @staticmethod
    def validate_xml_fields(
        xml_content: str,
        function_code: str,
        template_manager,
        msg_name: str = "",
        rq_uid: Optional[str] = None
    ) -> Optional[TDCCError]:
        """驗證 XML 欄位 - 使用新的錯誤分類（向後兼容）

        回傳:
        - None: 驗證通過
        - TDCCError: TDCC 錯誤物件
        """
        # 使用新的統一驗證方法
        return XMLFieldValidator.validate_complete_field_set(
            xml_content, function_code, template_manager, msg_name, rq_uid
        )
    
