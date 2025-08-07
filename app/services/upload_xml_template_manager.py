import os
from typing import Any, Dict, List, Optional, Union
import yaml
from loguru import logger
from pathlib import Path


class UploadXMLTemplateManager:
    """Upload功能的XML模板管理器"""
    
    def __init__(self, template_dir: str = "config/xml_templates/upload"):
        self.template_dir = Path(template_dir)
        self._templates_cache: Dict[str, Dict[str, Any]] = {}
        self._load_all_templates()
    
    def _load_all_templates(self):
        """載入所有Upload模板"""
        if not self.template_dir.exists():
            logger.error(f"Upload模板目錄不存在: {self.template_dir}")
            return
        
        # 載入所有.yaml模板檔案
        for yaml_file in self.template_dir.glob("*.yaml"):
            if yaml_file.name.startswith("_"):  # 忽略私有檔案
                continue
                
            try:
                template_name = yaml_file.stem  # 不含副檔名的檔名
                self._templates_cache[template_name] = self._load_template(yaml_file)
                logger.info(f"載入Upload模板: {template_name}")
            except Exception as e:
                logger.error(f"載入Upload模板失敗 {yaml_file}: {str(e)}")
    
    def _load_template(self, yaml_file: Path) -> Dict[str, Any]:
        """載入並解析單個模板檔案"""
        with open(yaml_file, 'r', encoding='utf-8') as f:
            template = yaml.safe_load(f)
        
        # 處理模板繼承 (extends)
        if 'extends' in template:
            parent_path = template['extends']
            if parent_path.startswith('./'):
                # 相對路徑，從當前模板目錄查找
                parent_file = self.template_dir / parent_path.replace('./', '')
            else:
                # 絕對路徑或其他格式
                parent_file = Path(parent_path)
            
            if parent_file.exists():
                parent_template = self._load_template(parent_file)
                # 合併父模板和子模板
                template = self._merge_templates(parent_template, template)
            else:
                logger.warning(f"找不到父模板: {parent_path}")
        
        return template
    
    def _merge_templates(self, parent: Dict[str, Any], child: Dict[str, Any]) -> Dict[str, Any]:
        """合併父模板和子模板"""
        merged = parent.copy()
        
        for key, value in child.items():
            if key == 'extends':
                continue  # 跳過extends關鍵字
            elif isinstance(value, dict) and key in merged:
                # 遞迴合併字典
                merged[key] = self._merge_templates(merged[key], value)
            else:
                # 覆蓋或新增
                merged[key] = value
        
        return merged
    
    def get_template(self, function_code: str) -> Optional[Dict[str, Any]]:
        """取得指定功能代碼的模板"""
        template_name = f"stp{function_code}_template"
        return self._templates_cache.get(template_name)
    
    def get_required_fields(self, function_code: str) -> List[str]:
        """取得指定功能的必要欄位"""
        template = self.get_template(function_code)
        if not template:
            return []
        
        # 優先使用 validation_overrides 中的 required_fields
        validation_overrides = template.get("fields_config", {}).get("validation_overrides", {})
        if "required_fields" in validation_overrides:
            return validation_overrides["required_fields"]
        
        # 否則使用 fields_config 中的 required_fields
        fields_config = template.get("fields_config", {})
        return fields_config.get("required_fields", [])
    
    def get_validation_rules(self, function_code: str) -> Dict[str, Any]:
        """取得指定功能的驗證規則"""
        template = self.get_template(function_code)
        if not template:
            return {}
        
        business_logic = template.get("business_logic", {})
        return {
            "special_validations": business_logic.get("special_validations", []),
            "conditional_rules": business_logic.get("conditional_rules", {}),
            "validation_overrides": template.get("fields_config", {}).get("validation_overrides", {})
        }
    
    def get_default_values(self, function_code: str) -> Dict[str, str]:
        """取得指定功能的預設值"""
        template = self.get_template(function_code)
        if not template:
            return {}
        
        fields_config = template.get("fields_config", {})
        return fields_config.get("default_overrides", {})
    
    def get_response_messages(self, function_code: str) -> Dict[str, Any]:
        """取得指定功能的回應訊息模板"""
        template = self.get_template(function_code)
        if not template:
            return {}
        
        return template.get("response_generation", {}).get("messages", {})
    
    def validate_field_format(self, function_code: str, field_name: str, field_value: str) -> tuple[bool, str]:
        """根據模板驗證欄位格式"""
        validation_rules = self.get_validation_rules(function_code)
        special_validations = validation_rules.get("special_validations", [])
        
        for validation in special_validations:
            if validation.get("field") == field_name:
                validation_type = validation.get("type")
                
                if validation_type == "regex":
                    import re
                    pattern = validation.get("pattern", "")
                    if not re.match(pattern, field_value):
                        description = validation.get("description", f"{field_name}格式錯誤")
                        return False, description
                
                elif validation_type == "enum":
                    allowed_values = validation.get("values", [])
                    if field_value not in allowed_values:
                        description = validation.get("description", f"{field_name}值必須是{allowed_values}其中之一")
                        return False, description
        
        return True, ""
    
    def validate_conditional_rules(self, function_code: str, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證條件性規則"""
        validation_rules = self.get_validation_rules(function_code)
        conditional_rules = validation_rules.get("conditional_rules", {})
        
        for rule_name, rule_config in conditional_rules.items():
            trigger = rule_config.get("trigger", "")
            
            # 簡單的條件判斷 (例如: "ePassBook == 'Y'")
            if self._evaluate_condition(trigger, request_data):
                requirements = rule_config.get("requirements", [])
                
                for requirement in requirements:
                    field = requirement.get("field")
                    validation_pattern = requirement.get("validation", "")
                    rule_desc = requirement.get("rule", "")
                    
                    field_value = request_data.get(field, "")
                    
                    # 檢查欄位是否存在且非空
                    if not field_value:
                        return False, f"{rule_desc}: {field}為必要欄位"
                    
                    # 檢查格式
                    if validation_pattern:
                        import re
                        if not re.match(validation_pattern, field_value):
                            return False, f"{rule_desc}: {field}格式錯誤"
        
        return True, ""
    
    def _evaluate_condition(self, condition: str, data: Dict[str, Any]) -> bool:
        """簡單的條件評估"""
        try:
            # 支援簡單的等於條件 (例如: "ePassBook == 'Y'")
            if " == " in condition:
                field, value = condition.split(" == ")
                field = field.strip()
                value = value.strip().strip("'\"")
                return data.get(field) == value
            
            # 支援其他條件格式...
            return False
            
        except Exception as e:
            logger.warning(f"條件評估失敗: {condition}, 錯誤: {str(e)}")
            return False
    
    def get_success_message(self, function_code: str, message_type: str = "default") -> str:
        """取得成功訊息"""
        messages = self.get_response_messages(function_code)
        success_messages = messages.get("success", {})
        
        if isinstance(success_messages, dict):
            return success_messages.get(message_type, success_messages.get("default", "處理成功"))
        else:
            return str(success_messages) if success_messages else "處理成功"
    
    def get_error_message(self, function_code: str, error_detail: str = "") -> str:
        """取得錯誤訊息"""
        messages = self.get_response_messages(function_code)
        error_template = messages.get("error", "處理失敗: {error_message}")
        
        return error_template.format(error_message=error_detail)
    
    def get_test_templates(self, function_code: str) -> Dict[str, Any]:
        """取得測試模板"""
        template = self.get_template(function_code)
        if not template:
            return {}
        
        return template.get("test_templates", {})
    
    def parse_xml_with_template(self, xml_content: str, function_code: str) -> Optional[Dict[str, Any]]:
        """使用模板解析Upload XML內容"""
        try:
            from lxml import etree
            
            root = etree.fromstring(xml_content.encode("utf-8"))
            
            # 解析標頭資訊
            header = self._parse_upload_header(root)
            
            # 根據功能代碼選擇對應的解析器
            if function_code == "140":
                result = self._parse_stp140_with_template(root, header, function_code)
                return result
            elif function_code == "146":
                result = self._parse_stp146_with_template(root, header, function_code)
                return result
            
            raise ValueError(f"不支援的Upload功能代碼: {function_code}")
            
        except Exception as e:
            logger.error(f"Upload XML模板解析錯誤: {str(e)}")
            return None
    
    def _parse_upload_header(self, root):
        """解析Upload功能的Header"""
        from app.models.xml_models import BlueStarUploadHeader
        return BlueStarUploadHeader(
            msg_name=root.get("MsgName", ""),
            xmlns=root.get("xmlns", "http://www.cedar.com.tw/bluestar/"),
            rq_uid=root.get("RqUid", ""),
        )
    
    def _parse_stp140_with_template(self, root, header, function_code: str) -> Dict[str, Any]:
        """使用模板解析STP140"""
        # 定義命名空間映射
        namespace = {'ns': 'http://www.cedar.com.tw/bluestar/'}
        
        # 基本資料解析
        result = {
            "header": header.__dict__,
        }
        
        # 從模板取得預設值
        default_values = self.get_default_values(function_code)
        
        # 解析所有可能的欄位
        field_mappings = {
            "TxCod": ["TxCod"],
            "BrkCod": ["BrkCod"], 
            "ExeBrkCod": ["ExeBrkCod"],
            "AccountNo": ["AccountNo"],
            "AccountNoLen": ["AccountNoLen"],
            "Name": ["Name"],
            "NameLen": ["NameLen"],
            "Name2": ["Name2"],
            "Name2Len": ["Name2Len"],
            "IdNo": ["IdNo"],
            "IdNoLen": ["IdNoLen"],
            "BusNo": ["BusNo"],
            "BusNoLen": ["BusNoLen"],
            "ActType": ["ActType"],
            "ActTypeLen": ["ActTypeLen"],
            "Birthday": ["Birthday"],
            "BirthdayLen": ["BirthdayLen"],
            "TelNo": ["TelNo"],
            "TelNoLen": ["TelNoLen"],
            "TelNo2": ["TelNo2"],
            "TelNo2Len": ["TelNo2Len"],
            "RegAddr": ["RegAddr"],
            "RegAddrLen": ["RegAddrLen"],
            "MailAddr": ["MailAddr"],
            "MailAddrLen": ["MailAddrLen"],
            "Zone": ["Zone"],
            "ZoneLen": ["ZoneLen"],
            "Agent": ["Agent"],
            "AgentLen": ["AgentLen"],
            "BankCod": ["BankCod"],
            "BankCodLen": ["BankCodLen"],
            "InqPwd": ["InqPwd"],
            "InqPwdLen": ["InqPwdLen"],
            "BankActNo": ["BankActNo"],
            "BankActNoLen": ["BankActNoLen"],
            "CINo": ["CINo"],
            "CINoLen": ["CINoLen"],
            "MobilePhone": ["MobilePhone"],
            "MobilePhoneLen": ["MobilePhoneLen"],
            "eMail": ["eMail"],
            "eMailLen": ["eMailLen"],
            "ePassBook": ["ePassBook"],
            "ePassBookLen": ["ePassBookLen"],
        }
        
        # 解析欄位
        for field_name, tag_variants in field_mappings.items():
            field_value = None
            
            for tag_name in tag_variants:
                # 嘗試帶命名空間的搜尋
                element = root.find(f".//ns:{tag_name}", namespace)
                if element is None:
                    # 嘗試不帶命名空間的搜尋
                    element = root.find(f".//{tag_name}")
                if element is not None and element.text:
                    field_value = element.text.strip()
                    break
            
            # 如果沒找到值，使用預設值
            if not field_value:
                field_value = default_values.get(field_name, "")
            
            result[field_name] = field_value
        
        return result
    
    def _parse_stp146_with_template(self, root, header, function_code: str) -> Dict[str, Any]:
        """使用模板解析STP146"""
        # 定義命名空間映射
        namespace = {'ns': 'http://www.cedar.com.tw/bluestar/'}
        
        # 基本資料解析
        result = {
            "header": header.__dict__,
        }
        
        # 從模板取得預設值
        default_values = self.get_default_values(function_code)
        
        # 解析所有可能的欄位
        field_mappings = {
            "TxCod": ["TxCod"],
            "BrkCod": ["BrkCod"],
            "ExeBrkCod": ["ExeBrkCod"],
            "AccountNo": ["AccountNo"],
            "AccountNoLen": ["AccountNoLen"],
            "ChangeItem": ["ChangeItem"],
            "ChangeItemLen": ["ChangeItemLen"],
            "ChangeData": ["ChangeData"],
            "ChangeDataLen": ["ChangeDataLen"],
            "ChangeData2": ["ChangeData2"],
            "ChangeData2Len": ["ChangeData2Len"],
        }
        
        # 解析欄位
        for field_name, tag_variants in field_mappings.items():
            field_value = None
            
            for tag_name in tag_variants:
                # 嘗試帶命名空間的搜尋
                element = root.find(f".//ns:{tag_name}", namespace)
                if element is None:
                    # 嘗試不帶命名空間的搜尋
                    element = root.find(f".//{tag_name}")
                if element is not None and element.text:
                    field_value = element.text.strip()
                    break
            
            # 如果沒找到值，使用預設值
            if not field_value:
                field_value = default_values.get(field_name, "")
            
            result[field_name] = field_value
        
        return result