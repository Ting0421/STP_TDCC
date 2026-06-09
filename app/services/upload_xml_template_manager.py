import os
import re
from typing import Any, Dict, List, Optional

import yaml
from loguru import logger
from lxml import etree

from app.models.upload_xml_model import BlueStarUploadHeader


class UploadXMLTemplateManager:
    """Upload功能的XML模板管理器，參考DownloadXMLTemplateManager架構"""

    def __init__(self, templates_dir: str = "./config/xml_templates/upload"):
        self.templates_dir = templates_dir
        self.templates_cache = {}
        self.common_fields = None

    def load_common_fields(self) -> Dict[str, Any]:
        """載入通用欄位定義"""
        if self.common_fields is not None:
            return self.common_fields

        common_fields_file = os.path.join(self.templates_dir, "upload_common_fields.yaml")

        try:
            if not os.path.exists(common_fields_file):
                logger.warning(f"Upload通用欄位定義檔案不存在: {common_fields_file}")
                return {}

            with open(common_fields_file, "r", encoding="utf-8") as f:
                self.common_fields = yaml.safe_load(f)

            logger.info(f"載入Upload通用欄位定義: {common_fields_file}")
            return self.common_fields

        except Exception as e:
            logger.error(f"載入Upload通用欄位定義失敗: {str(e)}")
            return {}

    def load_template(self, function_code: str) -> Optional[Dict[str, Any]]:
        """載入指定功能代碼的XML模板配置，支援繼承"""
        # Upload功能代碼格式: stp{function_code}_template.yaml (例如: stp140_template.yaml)
        template_file = os.path.join(self.templates_dir, f"stp{function_code}_template.yaml")

        if template_file in self.templates_cache:
            return self.templates_cache[template_file]

        try:
            if not os.path.exists(template_file):
                logger.warning(f"Upload XML模板檔案不存在: {template_file}")
                return None

            with open(template_file, "r", encoding="utf-8") as f:
                template = yaml.safe_load(f)

            # 處理繼承
            if "extends" in template:
                template = self._process_inheritance(template)

            self.templates_cache[template_file] = template
            logger.info(f"載入Upload XML模板: {template_file}")
            return template

        except Exception as e:
            logger.error(f"載入Upload XML模板失敗 {template_file}: {str(e)}")
            return None

    def _process_inheritance(self, template: Dict[str, Any]) -> Dict[str, Any]:
        """處理模板繼承"""
        # 載入通用欄位定義
        common_fields = self.load_common_fields()

        # 合併配置
        processed_template = template.copy()

        # 如果模板繼承了upload_common_fields，則進行欄位定義的合併
        if template.get("extends") == "./upload_common_fields.yaml":
            processed_template = self._merge_with_common_fields(template, common_fields)

        return processed_template

    def _merge_with_common_fields(self, template: Dict[str, Any], common_fields: Dict[str, Any]) -> Dict[str, Any]:
        """將專用模板與通用欄位定義合併"""
        merged = template.copy()

        # 移除extends指令
        if "extends" in merged:
            del merged["extends"]

        # 建立XML解析規則，保留子模板中已定義的 xml_parsing
        existing_xml_parsing = template.get("xml_parsing", {})
        existing_field_mappings = existing_xml_parsing.get("field_mappings", {})

        xml_parsing = {
            "field_mappings": {"common": {}},
            "default_values": {},
            "validation": {"required_fields": []}
        }

        # 獲取欄位名稱映射
        field_name_mapping = self._get_field_name_mapping()

        # 處理欄位配置
        fields_config = template.get("fields_config", {})
        field_definitions = common_fields.get("field_definitions", {})

        # 處理required_fields
        required_fields = fields_config.get("required_fields", [])
        common_field_defs = field_definitions.get("common", {})

        for field_name in required_fields:
            if field_name in common_field_defs:
                field_def = common_field_defs[field_name]

                # 獲取映射後的模型欄位名稱
                model_field_name = field_name_mapping.get(field_name, field_name)

                # 建立field_mappings，使用模型欄位名稱作為key
                xml_parsing["field_mappings"]["common"][model_field_name] = field_def.get("tag_variants", [field_name])

                # 設定預設值，使用模型欄位名稱
                if "default" in field_def:
                    xml_parsing["default_values"][model_field_name] = field_def["default"]

                # 加入必要欄位列表，使用模型欄位名稱
                if field_def.get("required", False):
                    xml_parsing["validation"]["required_fields"].append(model_field_name)

        # 應用預設值覆蓋，需要將欄位名稱映射
        default_overrides = fields_config.get("default_overrides", {})
        mapped_defaults = {}
        for xml_field_name, value in default_overrides.items():
            model_field_name = field_name_mapping.get(xml_field_name, xml_field_name)
            mapped_defaults[model_field_name] = value
        xml_parsing["default_values"].update(mapped_defaults)

        # 應用驗證規則覆蓋，需要將欄位名稱映射
        validation_overrides = fields_config.get("validation_overrides", {})
        mapped_validation = {}
        for key, value in validation_overrides.items():
            if key == "required_fields" and isinstance(value, list):
                # 映射必要欄位名稱
                mapped_required_fields = []
                for xml_field_name in value:
                    model_field_name = field_name_mapping.get(xml_field_name, xml_field_name)
                    mapped_required_fields.append(model_field_name)
                mapped_validation[key] = mapped_required_fields
            else:
                mapped_validation[key] = value
        xml_parsing["validation"].update(mapped_validation)

        # 合併子模板中已定義的 field_mappings（保留子模板的自定義區塊）
        for section_name, section_mappings in existing_field_mappings.items():
            if section_name != "common":
                xml_parsing["field_mappings"][section_name] = section_mappings

        # 將合併的解析規則加入模板
        merged["xml_parsing"] = xml_parsing


        # 加入通用結構資訊
        merged["xml_structure"] = common_fields.get("xml_structure", {})

        return merged

    def _get_field_name_mapping(self) -> Dict[str, str]:
        """自動生成XML欄位名稱到Pydantic模型欄位名稱的映射"""
        # 從Upload通用欄位定義中獲取所有欄位名稱
        common_fields = self.load_common_fields()
        field_definitions = common_fields.get("field_definitions", {}).get("common", {})

        mapping = {}
        for xml_field_name in field_definitions.keys():
            # 自動將XML欄位名稱轉換為snake_case
            python_field_name = self._xml_to_snake_case(xml_field_name)
            mapping[xml_field_name] = python_field_name

        return mapping

    def _xml_to_snake_case(self, xml_field_name: str) -> str:
        """將XML欄位名稱轉換為Python snake_case格式"""

        # 處理特殊情況 (acronym 縮寫不該每個大寫字母都插底線)
        # CINo 是「投信投顧代號 = CI No」縮寫；Pydantic model 用 ci_no，不是 c_i_no
        special_cases = {
            "TxCod": "tx_cod",
            "BrkCod": "brk_cod",
            "ExeBrkCod": "exe_brk_cod",
            "CINo": "ci_no",
            "CINoLen": "ci_no_len",
        }

        if xml_field_name in special_cases:
            return special_cases[xml_field_name]

        # 在大寫字母前插入底線，但不在字串開頭
        result = re.sub(r"(?<!^)(?=[A-Z])", "_", xml_field_name)

        # 轉換為小寫
        return result.lower()

    def _parse_upload_header(self, root):
        """解析Upload功能的Header"""

        return BlueStarUploadHeader(
            msg_name=root.get("MsgName", ""),
            xmlns=root.get("xmlns", "http://www.cedar.com.tw/bluestar/"),
            rq_uid=root.get("RqUid", ""),
        )

    def parse_xml_with_template(self, xml_content: str, function_code: str) -> Optional[Dict[str, Any]]:
        """使用模板解析XML內容"""
        template = self.load_template(function_code)
        if not template:
            return None

        try:
            root = etree.fromstring(xml_content.encode("utf-8"))

            # 檢查不合法欄位
            self._validate_xml_fields(root, template, function_code)

            result = {}

            # 解析BlueStar header資訊
            header = self._parse_upload_header(root)
            result["header"] = header

            # 將 header 屬性提升到頂層，方便驗證和使用
            result["RqUid"] = header.rq_uid
            result["App"] = root.get("App", "XML")  # 從 BlueStar 屬性獲取
            result["MsgName"] = header.msg_name


            # 解析通用欄位部分
            common_mappings = template["xml_parsing"]["field_mappings"]["common"]
            common_data = self._parse_section(root, common_mappings, None)
            result.update(common_data)

            # 應用預設值
            default_values = template["xml_parsing"]["default_values"]
            for key, default_value in default_values.items():
                if key not in result or not result[key]:
                    result[key] = default_value

            # 驗證必要欄位
            self._validate_required_fields(result, template)


            logger.info(f"Upload XML解析成功，功能代碼: {function_code}")
            return result

        except Exception as e:
            logger.error(f"Upload XML解析失敗: {str(e)}")
            return None

    def _parse_section(self, root, mappings: Dict[str, List[str]], section_name: str = None) -> Dict[str, Any]:
        """解析XML的特定區段或通用欄位"""
        result = {}

        # 定義命名空間映射，支援多種前綴
        namespaces = {
            "ns": "http://www.cedar.com.tw/bluestar/",
            "ns0": "http://www.cedar.com.tw/bluestar/",
            "bluestar": "http://www.cedar.com.tw/bluestar/",
        }

        for field_name, tag_variants in mappings.items():
            field_value = None

            # 如果指定了section，則先在section中搜尋
            if section_name:
                for prefix in namespaces.keys():
                    section_element = root.find(f".//{prefix}:{section_name}", namespaces)
                    if section_element is not None:
                        for tag_name in tag_variants:
                            # 嘗試帶命名空間搜尋
                            element = section_element.find(f".//{prefix}:{tag_name}", namespaces)
                            if element is None:
                                element = section_element.find(f".//{tag_name}")
                            if element is not None and element.text:
                                field_value = element.text.strip()
                                break
                        if field_value:
                            break

            # 如果在section中找不到或沒有指定section，則在整個文件中搜尋
            if not field_value:
                for tag_name in tag_variants:
                    # 嘗試多種命名空間前綴
                    for prefix in namespaces.keys():
                        element = root.find(f".//{prefix}:{tag_name}", namespaces)
                        if element is not None and element.text:
                            field_value = element.text.strip()
                            break
                    if field_value:
                        break

                    # 如果命名空間搜尋都失敗，嘗試不帶命名空間的搜尋
                    if not field_value:
                        element = root.find(f".//{tag_name}")
                        if element is not None and element.text:
                            field_value = element.text.strip()
                            break

            # 總是加入欄位，即使為空值 - 讓後續驗證決定是否有效
            result[field_name] = field_value if field_value is not None else ""

        return result

    def _validate_xml_fields(self, root, template: Dict[str, Any], function_code: str):
        """驗證XML中的所有欄位是否合法"""
        # 獲取所有允許的欄位標籤
        allowed_tags = set()
        
        # 從模板中取得所有允許的標籤
        common_mappings = template["xml_parsing"]["field_mappings"]["common"]
        for field_name, tag_variants in common_mappings.items():
            allowed_tags.update(tag_variants)
        
        # 檢查XML中的所有元素
        for element in root.iter():
            # 跳過根元素和命名空間聲明元素
            if element.tag in ["{http://www.cedar.com.tw/bluestar/}BlueStar", "BlueStar"]:
                continue
                
            # 提取標籤名稱（移除命名空間）
            tag_name = element.tag
            if "}" in tag_name:
                tag_name = tag_name.split("}")[-1]
            
            # 檢查是否為允許的標籤
            if tag_name not in allowed_tags and element.text and element.text.strip():
                raise ValueError(f"不合法欄位 {tag_name}")

    def _validate_required_fields(self, data: Dict[str, Any], template: Dict[str, Any]):
        """驗證必要欄位"""
        validation = template.get("xml_parsing", {}).get("validation", {})
        required_fields = validation.get("required_fields", [])

        for field in required_fields:
            if field not in data or not data[field]:
                raise ValueError(f"缺少必要欄位: {field}")

    def get_response_message(
        self, function_code: str, message_type: str = "default", success: bool = True, error_message: str = ""
    ) -> str:
        """取得回應訊息"""
        template = self.load_template(function_code)
        if not template:
            return f"處理完成" if success else f"處理失敗: {error_message}"

        messages = template.get("response_generation", {}).get("messages", {})

        if success:
            success_messages = messages.get("success", {})
            if isinstance(success_messages, dict):
                return success_messages.get(message_type, success_messages.get("default", "處理完成"))
            else:
                return str(success_messages) if success_messages else "處理完成"
        else:
            error_template = messages.get("error", "處理失敗: {error_message}")
            return error_template.format(error_message=error_message)

    def get_supported_functions(self) -> List[str]:
        """取得所有支援的功能代碼"""
        functions = []
        if not os.path.exists(self.templates_dir):
            return functions

        for filename in os.listdir(self.templates_dir):
            if filename.startswith("stp") and filename.endswith("_template.yaml"):
                # 從檔名提取功能代碼 (例如: stp140_template.yaml -> 140)
                function_code = filename.replace("stp", "").replace("_template.yaml", "")
                functions.append(function_code)

        return sorted(functions)

    def get_test_template(self, function_code: str, test_case: str) -> Optional[Dict[str, Any]]:
        """取得測試模板"""
        template = self.load_template(function_code)
        if not template:
            return None

        test_templates = template.get("test_templates", {})
        return test_templates.get(test_case)

    def get_required_fields(self, function_code: str) -> List[str]:
        """取得指定功能的必要欄位"""
        template = self.load_template(function_code)
        if not template:
            return []

        # 如果有xml_parsing結構，優先使用
        if "xml_parsing" in template:
            return template["xml_parsing"]["validation"].get("required_fields", [])

        # 舊的解析方式：優先使用 validation_overrides 中的 required_fields
        validation_overrides = template.get("fields_config", {}).get("validation_overrides", {})
        if "required_fields" in validation_overrides:
            return validation_overrides["required_fields"]

        # 否則使用 fields_config 中的 required_fields
        fields_config = template.get("fields_config", {})
        return fields_config.get("required_fields", [])

    def get_validation_rules(self, function_code: str) -> Dict[str, Any]:
        """取得指定功能的驗證規則"""
        template = self.load_template(function_code)
        if not template:
            return {}

        business_logic = template.get("business_logic", {})
        return {
            "special_validations": business_logic.get("special_validations", []),
            "conditional_rules": business_logic.get("conditional_rules", {}),
            "validation_overrides": template.get("fields_config", {}).get("validation_overrides", {}),
        }

    def get_default_values(self, function_code: str) -> Dict[str, str]:
        """取得指定功能的預設值"""
        template = self.load_template(function_code)
        if not template:
            return {}

        # 如果有xml_parsing結構，優先使用
        if "xml_parsing" in template:
            return template["xml_parsing"].get("default_values", {})

        # 否則使用舊的方式
        fields_config = template.get("fields_config", {})
        return fields_config.get("default_overrides", {})

    def validate_field_format(self, function_code: str, field_name: str, field_value: str) -> tuple[bool, str]:
        """驗證欄位格式"""
        template = self.load_template(function_code)
        if not template:
            return True, ""

        # 獲取驗證規則
        validation_rules = self.get_validation_rules(function_code)
        special_validations = validation_rules.get("special_validations", [])

        # 建立欄位名稱映射，支援雙向查找
        field_mapping = self._get_field_name_mapping()
        reverse_mapping = {v: k for k, v in field_mapping.items()}

        # 嘗試找到對應的XML欄位名稱
        xml_field_name = reverse_mapping.get(field_name, field_name)

        for validation in special_validations:
            validation_field = validation.get("field")
            # 支援模板中使用XML欄位名稱或Python欄位名稱
            if validation_field in (field_name, xml_field_name):
                validation_type = validation.get("type")

                if validation_type == "enum":
                    # 枚舉值驗證
                    valid_values = validation.get("values", [])
                    if field_value not in valid_values:
                        description = validation.get("description", f"{field_name}格式錯誤")
                        return False, description

                elif validation_type == "regex":
                    # 正則表達式驗證
                    pattern = validation.get("pattern", "")
                    if pattern and not re.match(pattern, field_value):
                        description = validation.get("description", f"{field_name}格式錯誤")
                        return False, description

        return True, ""

    def validate_conditional_rules(self, function_code: str, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證條件性規則"""
        template = self.load_template(function_code)
        if not template:
            return True, ""

        # 獲取條件性規則
        validation_rules = self.get_validation_rules(function_code)
        conditional_rules = validation_rules.get("conditional_rules", {})

        # 目前暫時返回成功，因為大部分Upload功能沒有複雜的條件性規則
        # 如果需要實現特定的條件性驗證，可以在這裡擴展
        return True, ""
