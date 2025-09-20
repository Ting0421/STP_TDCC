import os
import zipfile
from datetime import datetime
from typing import List, Optional

from loguru import logger

from app.utils.timezone import get_date_string


class TDCCNamingUtils:
    """TDCC檔案命名工具類"""

    @staticmethod
    def generate_filename_from_template(
        request_data: dict, function_code: str, template_manager, file_extension: str, date_str: Optional[str] = None
    ) -> str:
        """
        基於模板配置生成檔案名稱 - 統一檔案命名邏輯

        Args:
            request_data: 請求資料
            function_code: 功能代碼 (如 "165F_FTP")
            template_manager: 模板管理器
            file_extension: 檔案擴展名 (如 ".zip", ".xml", ".txt")
            date_str: 可選的日期字符串

        Returns:
            完整的檔案名稱
        """
        try:
            # 取得模板定義的 options
            template = template_manager.load_template(function_code)
            if not template:
                logger.warning(f"Template not found for {function_code}, using fallback naming")
                return TDCCNamingUtils._generate_fallback_filename(
                    request_data, function_code, file_extension, date_str
                )

            response_gen = template.get("response_generation", {})
            file_naming = response_gen.get("file_naming", {})
            options_included = file_naming.get("options_included", [])

            # 提取基本欄位
            participant_code = request_data.get(
                "brkcod", request_data.get("brk_cod", request_data.get("broker_no", "1480"))
            )
            transaction_code = function_code.replace("F_FTP", "")
            if date_str is None:
                date_str = get_date_string()
            sequence = request_data.get("file_no", request_data.get("fileno", "999999"))

            # 根據模板配置提取 options
            options = []
            for option_name in options_included:
                option_value = request_data.get(option_name)
                if option_value is not None:
                    options.append(str(option_value))
                else:
                    logger.warning(f"Missing option for filename: {option_name}")

            # 生成檔案名稱
            base_name = f"{participant_code}_{transaction_code}_{date_str}"
            if options:
                options_str = "_".join(options)
                base_name += f"_{options_str}"
            base_name += f"_{sequence}{file_extension}"

            return base_name

        except Exception as e:
            logger.error(f"Template-based filename generation failed: {str(e)}")
            return TDCCNamingUtils._generate_fallback_filename(request_data, function_code, file_extension, date_str)

    @staticmethod
    def _generate_fallback_filename(
        request_data: dict, function_code: str, file_extension: str, date_str: Optional[str] = None
    ) -> str:
        """備用檔案命名邏輯"""
        participant_code = request_data.get(
            "brkcod", request_data.get("brk_cod", request_data.get("broker_no", "1480"))
        )
        transaction_code = function_code.replace("F_FTP", "")
        if date_str is None:
            date_str = datetime.now().strftime("%Y%m%d")
        time_str = datetime.now().strftime("%H%M%S")
        return f"{participant_code}_{transaction_code}_{date_str}_{time_str}_fallback{file_extension}"

    # ==============================================
    # 舊版方法 - 保持向後兼容性，但建議使用 generate_filename_from_template()
    # ==============================================

    @staticmethod
    def generate_success_filename(
        participant_code: str,
        transaction_code: str,
        options: Optional[List[str]] = None,
        sequence: str = "999999",
        date_str: Optional[str] = None,
    ) -> str:
        """
        生成成功處理檔案名稱 (.ZIP)
        格式: 參加人代號_交易代號_YYYYMMDD_[選項1_選項2...]_序號.ZIP
        """
        if date_str is None:
            date_str = get_date_string()

        base_name = f"{participant_code}_{transaction_code}_{date_str}"

        if options:
            options_str = "_".join(options)
            base_name += f"_{options_str}"

        base_name += f"_{sequence}.ZIP"
        return base_name

    @staticmethod
    def generate_failure_filename(
        participant_code: str,
        transaction_code: str,
        options: Optional[List[str]] = None,
        sequence: str = "999999",
        date_str: Optional[str] = None,
    ) -> str:
        """
        生成失敗處理檔案名稱 (.XML)
        格式: 參加人代號_交易代號_YYYYMMDD_[選項1_選項2...]_序號.XML
        """
        if date_str is None:
            date_str = get_date_string()

        base_name = f"{participant_code}_{transaction_code}_{date_str}"

        if options:
            options_str = "_".join(options)
            base_name += f"_{options_str}"

        base_name += f"_{sequence}.XML"
        return base_name

    @staticmethod
    def generate_temp_txt_filename(
        participant_code: str,
        transaction_code: str,
        options: Optional[List[str]] = None,
        sequence: str = "999999",
        date_str: Optional[str] = None,
    ) -> str:
        """
        生成臨時TXT檔案名稱（壓縮前）
        格式: 參加人代號_交易代號_YYYYMMDD_[選項1_選項2...]_序號.TXT
        """
        if date_str is None:
            date_str = get_date_string()

        base_name = f"{participant_code}_{transaction_code}_{date_str}"

        if options:
            options_str = "_".join(options)
            base_name += f"_{options_str}"

        base_name += f"_{sequence}.TXT"
        return base_name

    @staticmethod
    def create_zip_from_txt(txt_file_path: str, zip_file_path: str) -> bool:
        """
        將TXT檔案壓縮為ZIP檔案
        """
        try:
            with zipfile.ZipFile(zip_file_path, "w", zipfile.ZIP_DEFLATED) as zipf:
                zipf.write(txt_file_path, os.path.basename(txt_file_path))
            return True
        except Exception as e:
            print(f"壓縮檔案失敗: {str(e)}")
            return False

    @staticmethod
    def generate_error_xml_content(error_message: str, transaction_code: str) -> str:
        """
        生成錯誤XML內容
        """
        return f"""<?xml version="1.0" encoding="UTF-8"?>
<BlueStar MsgName="{transaction_code}" 
         xmlns="http://www.cedar.com.tw/bluestar/" 
         Status="1">
    <STATUS>1</STATUS>
    <ERRORMSG>{error_message}</ERRORMSG>
</BlueStar>"""

    @staticmethod
    def generate_base_filename(
        participant_code: str,
        transaction_code: str,
        options: Optional[List[str]] = None,
        sequence: str = "999999",
        date_str: Optional[str] = None,
    ) -> str:
        """
        生成基礎檔案名稱 (不包含副檔名)
        格式: 參加人代號_交易代號_YYYYMMDD_[選項1_選項2...]_序號
        """
        if date_str is None:
            date_str = get_date_string()

        base_name = f"{participant_code}_{transaction_code}_{date_str}"

        if options:
            options_str = "_".join(options)
            base_name += f"_{options_str}"

        base_name += f"_{sequence}"
        return base_name

    @staticmethod
    def parse_sequence_number(request_data: dict) -> str:
        """
        解析序號，夜間靜態資料使用999999，日間動態資料使用6位數字
        """
        # 如果有指定序號則使用，否則使用999999作為預設
        file_no = request_data.get("file_no", "999999")
        if file_no and len(file_no) == 6 and file_no.isdigit():
            return file_no
        return "999999"
