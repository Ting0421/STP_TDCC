import os
import re
from typing import Any, Dict, List, Optional

import yaml
from loguru import logger
from lxml import etree

from app.models.download_xml_model import BlueStarDownloadHeader


class DownloadXMLTemplateManager:
    """通用XML模板管理器，支援模板繼承"""

    def __init__(self, templates_dir: str = "./config/xml_templates/download"):
        self.templates_dir = templates_dir
        self.templates_cache = {}
        self.common_fields = None

    def load_common_fields(self) -> Dict[str, Any]:
        """載入通用欄位定義"""
        if self.common_fields is not None:
            return self.common_fields

        common_fields_file = os.path.join(self.templates_dir, "download_common_fields.yaml")

        try:
            if not os.path.exists(common_fields_file):
                logger.warning(f"通用欄位定義檔案不存在: {common_fields_file}")
                return {}

            with open(common_fields_file, "r", encoding="utf-8") as f:
                self.common_fields = yaml.safe_load(f)

            logger.info(f"載入通用欄位定義: {common_fields_file}")
            return self.common_fields

        except Exception as e:
            logger.error(f"載入通用欄位定義失敗: {str(e)}")
            return {}

    def load_template(self, function_code: str) -> Optional[Dict[str, Any]]:
        """載入指定功能代碼的XML模板配置，支援繼承"""
        # 從function_code提取transaction_code (例如: 165F_FTP -> 165)
        transaction_code = function_code.replace("F_FTP", "")
        template_file = os.path.join(self.templates_dir, f"fpc{transaction_code}_template.yaml")

        if template_file in self.templates_cache:
            return self.templates_cache[template_file]

        try:
            if not os.path.exists(template_file):
                logger.warning(f"XML模板檔案不存在: {template_file}")
                return None

            with open(template_file, "r", encoding="utf-8") as f:
                template = yaml.safe_load(f)

            # 處理繼承
            if "extends" in template:
                template = self._process_inheritance(template)

            self.templates_cache[template_file] = template
            logger.info(f"載入XML模板: {template_file}")
            return template

        except Exception as e:
            logger.error(f"載入XML模板失敗 {template_file}: {str(e)}")
            return None

    def _process_inheritance(self, template: Dict[str, Any]) -> Dict[str, Any]:
        """處理模板繼承"""
        # 載入通用欄位定義
        common_fields = self.load_common_fields()

        # 合併配置
        processed_template = template.copy()

        # 如果模板繼承了download_common_fields，則進行欄位定義的合併
        if template.get("extends") == "./download_common_fields.yaml":
            processed_template = self._merge_with_common_fields(template, common_fields)

        return processed_template

    def _merge_with_common_fields(self, template: Dict[str, Any], common_fields: Dict[str, Any]) -> Dict[str, Any]:
        """將專用模板與通用欄位定義合併"""
        merged = template.copy()

        # 移除extends指令
        if "extends" in merged:
            del merged["extends"]

        # 建立XML解析規則
        xml_parsing = {"field_mappings": {"common": {}}, "default_values": {}, "validation": {"required_fields": []}}

        # 獲取欄位名稱映射
        field_name_mapping = self._get_field_name_mapping()

        # 處理欄位配置
        fields_config = template.get("fields_config", {})
        field_definitions = common_fields.get("field_definitions", {})

        # 處理required_fields (現在是單一列表，不分section，直接使用PDF標準欄位名稱)
        required_fields = fields_config.get("required_fields", [])
        common_field_defs = field_definitions.get("common", {})

        for field_name in required_fields:
            # 直接使用PDF標準欄位名稱，不需要映射
            if field_name in common_field_defs:
                field_def = common_field_defs[field_name]

                # 獲取映射後的模型欄位名稱
                model_field_name = field_name_mapping.get(field_name, field_name)

                # 建立field_mappings，使用模型欄位名稱作為key
                xml_parsing["field_mappings"]["common"][model_field_name] = field_def.get("tag_variants", [field_name])

                # 設定預設值，使用模型欄位名稱
                if "default" in field_def:
                    xml_parsing["default_values"][model_field_name] = field_def["default"]

                # 直接加入必要欄位列表，不檢查common_fields的required屬性
                # 因為模板中的required_fields列表就是最終定義
                xml_parsing["validation"]["required_fields"].append(model_field_name)

        # 應用預設值覆蓋，需要將欄位名稱映射
        default_overrides = fields_config.get("default_overrides", {})
        mapped_defaults = {}
        for xml_field_name, value in default_overrides.items():
            model_field_name = field_name_mapping.get(xml_field_name, xml_field_name)
            mapped_defaults[model_field_name] = value
        xml_parsing["default_values"].update(mapped_defaults)

        # 移除validation_overrides邏輯，因為required_fields已在上方直接處理
        # 模板中的required_fields列表即為最終的必要欄位定義

        # 將合併的解析規則加入模板
        merged["xml_parsing"] = xml_parsing

        # 加入通用結構資訊
        merged["xml_structure"] = common_fields.get("xml_structure", {})
        merged["file_naming_rules"] = common_fields.get("file_naming", {})

        return merged

    def _get_field_name_mapping(self) -> Dict[str, str]:
        """自動生成XML欄位名稱到Pydantic模型欄位名稱的映射"""
        # 從通用欄位定義中獲取所有欄位名稱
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

        # 處理特殊情況
        special_cases = {"autoftpfun": "autoftpfun"}  # 保持原樣

        if xml_field_name in special_cases:
            return special_cases[xml_field_name]

        # 在大寫字母前插入底線，但不在字串開頭
        # 例如: TxCod -> Tx_Cod, BrokerNoLen -> Broker_No_Len
        result = re.sub(r"(?<!^)(?=[A-Z])", "_", xml_field_name)

        # 轉換為小寫
        return result.lower()

    def _parse_header(self, root):
        """解析BlueStar header資訊"""

        return BlueStarDownloadHeader(
            msg_name=root.get("MsgName", "Auto_FTP"),
            xmlns=root.get("xmlns", "http://www.cedar.com.tw/bluestar/"),
            rq_uid=root.get("RqUid", ""),
            app=root.get("App", "XML"),
        )

    def parse_xml_with_template(self, xml_content: str, function_code: str) -> Optional[Dict[str, Any]]:
        """使用模板解析XML內容"""
        template = self.load_template(function_code)
        if not template:
            return None

        try:
            root = etree.fromstring(xml_content.encode("utf-8"))
            result = {}

            # 解析BlueStar header資訊
            result["header"] = self._parse_header(root)

            # 檢查模板是否有xml_parsing配置
            if "xml_parsing" not in template:
                logger.error(f"模板缺少xml_parsing配置: {function_code}")
                return None

            # 解析通用欄位部分
            common_mappings = template["xml_parsing"]["field_mappings"]["common"]
            common_data = self._parse_section(root, common_mappings, None)  # 不限定section
            result.update(common_data)

            # 欄位驗證現在統一在 XMLFieldValidator 中處理
            # 這裡只負責解析和應用預設值
            default_values = template["xml_parsing"]["default_values"]
            for key, default_value in default_values.items():
                if key not in result or not result[key]:
                    result[key] = default_value

            logger.info(f"XML解析成功，功能代碼: {function_code}")
            return result

        except Exception as e:
            logger.error(f"XML解析失敗: {str(e)}")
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

    def _extract_basic_fields_for_error_file(self, xml_content: str) -> Dict[str, Any]:
        """提取基本欄位用於錯誤檔案命名 - 即使驗證失敗也能提取"""
        try:
            root = etree.fromstring(xml_content.encode("utf-8"))
            result = {}

            # 定義命名空間
            namespaces = {
                "ns": "http://www.cedar.com.tw/bluestar/",
                "ns0": "http://www.cedar.com.tw/bluestar/",
                "bluestar": "http://www.cedar.com.tw/bluestar/",
            }

            # 基本必要欄位
            essential_fields = {
                "BrkCod": ["BrkCod", "brkcod"],
                "TxCod": ["TxCod", "txcod"],
                "BrokerNo": ["BrokerNo", "brokerno"],
                "Option1": ["Option1", "option1"],
                "Option2": ["Option2", "option2"],
                "FileNo": ["FileNo", "fileno"]
            }

            for field_name, tag_variants in essential_fields.items():
                field_value = None

                # 嘗試各種標籤變體
                for tag_name in tag_variants:
                    # 先嘗試帶命名空間的查找
                    for ns_prefix in namespaces:
                        xpath = f".//{ns_prefix}:{tag_name}"
                        element = root.find(xpath, namespaces)
                        if element is not None and element.text:
                            field_value = element.text.strip()
                            break

                    if field_value:
                        break

                    # 再嘗試不帶命名空間的查找
                    xpath = f".//{tag_name}"
                    element = root.find(xpath)
                    if element is not None and element.text:
                        field_value = element.text.strip()
                        break

                # 儲存找到的值（即使為None也存，表示該欄位確實不存在）
                result[field_name.lower()] = field_value

            return result

        except Exception as e:
            logger.error(f"提取基本欄位失敗: {str(e)}")
            return {}

    def _get_file_composition_fields(self, function_code: str) -> set:
        """根據模板配置獲取檔案組成必要欄位"""
        try:
            template = self.load_template(function_code)
            if not template:
                # 預設的檔案組成欄位
                return {"BrokerNo", "brkcod", "TxCod", "txcod", "FileNo", "fileno", "Option1", "option1"}

            # 基本的檔案組成欄位
            file_composition_fields = {"BrokerNo", "brkcod", "TxCod", "txcod", "FileNo", "fileno"}

            # 從模板的 file_naming 配置中提取選項欄位
            response_gen = template.get("response_generation", {})
            file_naming = response_gen.get("file_naming", {})
            options_included = file_naming.get("options_included", [])

            # 將選項欄位加入檔案組成必要欄位
            for option in options_included:
                # 支援不同的命名方式
                if option.lower() == "option1":
                    file_composition_fields.update({"Option1", "option1"})
                elif option.lower() == "option2":
                    file_composition_fields.update({"Option2", "option2"})
                elif option.lower() == "inq_type":
                    file_composition_fields.update({"InqType", "inqtype", "inq_type"})

            logger.debug(f"功能 {function_code} 的檔案組成必要欄位: {file_composition_fields}")
            return file_composition_fields

        except Exception as e:
            logger.error(f"取得檔案組成欄位失敗 {function_code}: {str(e)}")
            # 回傳預設的檔案組成欄位
            return {"BrokerNo", "brkcod", "TxCod", "txcod", "FileNo", "fileno", "Option1", "option1"}

    def get_response_message(
        self, function_code: str, option1: str, success: bool = True, error_message: str = ""
    ) -> str:
        """取得回應訊息"""
        template = self.load_template(function_code)
        if not template:
            return "處理完成" if success else f"處理失敗: {error_message}"

        messages = template.get("response_generation", {}).get("messages", {})

        if success:
            success_messages = messages.get("success", {})
            return success_messages.get(option1, "處理完成")

        error_template = messages.get("error", "處理失敗: {error_message}")
        return error_template.format(error_message=error_message)

    def get_supported_functions(self) -> List[str]:
        """取得所有支援的功能代碼"""
        functions = []
        if not os.path.exists(self.templates_dir):
            return functions

        for filename in os.listdir(self.templates_dir):
            if filename.startswith("fpc") and filename.endswith("_template.yaml"):
                # 從檔名提取功能代碼 (例如: fpc165_template.yaml -> 165F_FTP)
                transaction_code = filename.replace("fpc", "").replace("_template.yaml", "")
                function_code = f"{transaction_code}F_FTP"
                functions.append(function_code)

        return sorted(functions)
