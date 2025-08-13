import os
from typing import Any, Dict, Optional

from loguru import logger

from app.handlers.download.base_handler import BaseHandler
from app.models.base_xml_model import APIResponse
from app.models.download_xml_model import FPC781Request
from app.services.file_matcher import FileMatcherService
from app.utils.tdcc_naming import TDCCNamingUtils
from app.utils.timezone import get_current_time


class FPC781Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        self.file_matcher = FileMatcherService()

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 解析FPC781請求
            fpc781_request = FPC781Request(**request_data)

            # 模擬生成預收款券圈存解圈異動明細資料
            response_file = self.generate_response_file(request_data)

            # 根據Option1決定訊息
            option1 = fpc781_request.option1
            category_type = self._get_category_type_name(option1)

            return APIResponse(
                success=True,
                message=f"FPC781預收款券圈存解圈異動明細({category_type})收檔處理完成",
                data={
                    "tx_cod": fpc781_request.tx_cod,
                    "brk_cod": fpc781_request.brk_cod,
                    "broker_no": fpc781_request.broker_no,
                    "custodian_no": getattr(fpc781_request, "custodian_no", "0000"),
                    "option1": fpc781_request.option1,
                    "category_type": category_type,
                    "processed_time": get_current_time().isoformat(),
                },
                file_path=response_file,
            )

        except Exception as e:
            logger.error(f"FPC781處理失敗: {str(e)}")
            return APIResponse(success=False, message=f"FPC781處理失敗: {str(e)}")

    def _get_category_type_name(self, option1: str) -> str:
        """根據Option1取得類別名稱"""
        type_mapping = {"0": "全部", "1": "款項", "2": "證券"}
        return type_mapping.get(option1, f"未知類別({option1})")

    def _get_format_name(self, option1: str) -> str:
        """根據Option1取得格式名稱"""
        format_mapping = {"0": "all_types", "1": "funds_only", "2": "securities_only"}  # 全部  # 款項  # 證券
        return format_mapping.get(option1, "all_types")

    def _get_category_description(self, option1: str) -> str:
        """根據Option1取得類別詳細說明"""
        descriptions = {
            "0": "包含款項和證券的所有圈存解圈異動記錄",
            "1": "僅包含款項圈存解圈異動記錄",
            "2": "僅包含證券圈存解圈異動記錄",
        }
        return descriptions.get(option1, "未知類別")

    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        """
        使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案並重新命名
        FPC781 檔案命名格式：brkid_filecode_yyyymmdd_option1_SN
        """
        try:
            logger.info("開始使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案 (FPC781)")

            # 使用檔案匹配服務處理整個流程
            zip_file_path = self.file_matcher.process_file_request(request_data)

            if zip_file_path:
                logger.info(f"FPC781回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("檔案處理失敗，生成錯誤XML檔案")
                return self._generate_error_file(request_data, "找不到匹配的檔案或檔案處理失敗")

        except Exception as e:
            logger.error(f"FPC781檔案生成失敗: {str(e)}")
            # 生成錯誤XML檔案
            return self._generate_error_file(request_data, str(e))

    def _generate_error_file(self, request_data: Dict[str, Any], error_message: str) -> Optional[str]:
        """生成錯誤XML檔案"""
        try:
            # 取得TDCC命名參數
            participant_code = request_data.get("brk_cod", "1480")
            transaction_code = "781"
            option1 = request_data.get("option1", "0")
            # FPC781檔名格式：參加人_交易代號_日期_option1_序號
            options = [option1]
            sequence = TDCCNamingUtils.parse_sequence_number(request_data)

            # 確保目錄存在
            output_dir = "./data/files"
            os.makedirs(output_dir, exist_ok=True)

            # 生成錯誤XML檔案
            xml_filename = TDCCNamingUtils.generate_failure_filename(
                participant_code, transaction_code, options, sequence
            )
            xml_file_path = os.path.join(output_dir, xml_filename)

            # 生成錯誤XML內容
            xml_content = TDCCNamingUtils.generate_error_xml_content(error_message, transaction_code)

            with open(xml_file_path, "w", encoding="utf-8") as f:
                f.write(xml_content)

            logger.error(f"FPC781錯誤檔案已生成: {xml_file_path}")
            return xml_file_path

        except Exception as e:
            logger.error(f"FPC781錯誤檔案生成失敗: {str(e)}")
            return None
