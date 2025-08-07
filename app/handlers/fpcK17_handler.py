import os
from typing import Any, Dict, Optional

from loguru import logger

from app.handlers.base_handler import BaseHandler
from app.models.xml_models import APIResponse, FPCK17Request
from app.services.file_matcher import FileMatcherService
from app.utils.tdcc_naming import TDCCNamingUtils
from app.utils.timezone import get_current_time


class FPCK17Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        self.file_matcher = FileMatcherService()

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 解析FPC K17請求
            fpck17_request = FPCK17Request(**request_data)

            # 模擬生成保管機構逐筆/帳號別確認通知資料
            response_file = self.generate_response_file(request_data)

            # 根據InqType和Option1決定訊息
            inq_type = fpck17_request.inq_type
            option1 = fpck17_request.option1
            query_type_name = self._get_query_type_name(inq_type)
            confirm_type_name = self._get_confirm_type_name(option1)

            return APIResponse(
                success=True,
                message=f"FPC K17保管機構逐筆/帳號別確認通知-{query_type_name}{confirm_type_name}收檔處理完成",
                data={
                    "tx_cod": fpck17_request.tx_cod,
                    "brk_cod": fpck17_request.brk_cod,
                    "broker_no": fpck17_request.broker_no,
                    "match_date": getattr(fpck17_request, 'match_date', '0000000'),
                    "custodian_no": fpck17_request.custodian_no,
                    "inq_type": fpck17_request.inq_type,
                    "option1": fpck17_request.option1,
                    "query_type": query_type_name,
                    "confirm_type": confirm_type_name,
                    "processed_time": get_current_time().isoformat(),
                },
                file_path=response_file,
            )

        except Exception as e:
            logger.error(f"FPC K17處理失敗: {str(e)}")
            return APIResponse(success=False, message=f"FPC K17處理失敗: {str(e)}")

    def _get_query_type_name(self, inq_type: str) -> str:
        """根據InqType取得查詢類別名稱"""
        type_mapping = {"1": "保管機構", "2": "證券商"}
        return type_mapping.get(inq_type, f"未知查詢類別({inq_type})")

    def _get_confirm_type_name(self, option1: str) -> str:
        """根據Option1取得確認類別名稱"""
        type_mapping = {
            "0": "全部",
            "1": "已完成", 
            "2": "未完成",
            "3": "未預撥",
            "4": "未通知"
        }
        return type_mapping.get(option1, f"未知確認類別({option1})")

    def _get_format_name(self, inq_type: str, option1: str) -> str:
        """根據InqType和Option1取得格式名稱"""
        # 使用組合方式命名格式
        inq_type_map = {"1": "custodian", "2": "broker"}  # 保管機構  # 證券商
        option1_map = {
            "0": "all",        # 全部
            "1": "completed",  # 已完成
            "2": "incomplete", # 未完成
            "3": "not_advance",# 未預撥
            "4": "not_notify"  # 未通知
        }

        format_prefix = inq_type_map.get(inq_type, "custodian")
        format_suffix = option1_map.get(option1, "all")
        return f"{format_prefix}_{format_suffix}"

    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        """
        使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案並重新命名
        FPC K17 檔案命名格式：brkid_filecode_yyyymmdd_inq_type_option1_SN
        """
        try:
            logger.info("開始使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案 (FPC K17)")

            # 使用檔案匹配服務處理整個流程
            zip_file_path = self.file_matcher.process_file_request(request_data)

            if zip_file_path:
                logger.info(f"FPC K17回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("檔案處理失敗，生成錯誤XML檔案")
                return self._generate_error_file(request_data, "找不到匹配的檔案或檔案處理失敗")

        except Exception as e:
            logger.error(f"FPC K17檔案生成失敗: {str(e)}")
            # 生成錯誤XML檔案
            return self._generate_error_file(request_data, str(e))


    def _generate_error_file(self, request_data: Dict[str, Any], error_message: str) -> Optional[str]:
        """生成錯誤XML檔案"""
        try:
            # 取得TDCC命名參數
            participant_code = request_data.get("brk_cod", "1480")
            transaction_code = "K17"
            inq_type = request_data.get("inq_type", "1")
            option1 = request_data.get("option1", "0")
            # FPC K17檔名格式：參加人_交易代號_日期_inq_type_option1_序號
            options = [inq_type, option1]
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

            logger.error(f"FPC K17錯誤檔案已生成: {xml_file_path}")
            return xml_file_path

        except Exception as e:
            logger.error(f"FPC K17錯誤檔案生成失敗: {str(e)}")
            return None