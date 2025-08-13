import os
from typing import Any, Dict, Optional

from loguru import logger

from app.handlers.download.base_handler import BaseHandler
from app.models.base_xml_model import APIResponse
from app.models.download_xml_model import FPCB98Request
from app.services.file_matcher import FileMatcherService
from app.utils.tdcc_naming import TDCCNamingUtils
from app.utils.timezone import get_current_time


class FPCB98Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        self.file_matcher = FileMatcherService()

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 解析FPC B98請求
            fpcb98_request = FPCB98Request(**request_data)

            # 模擬生成保管機構賣出撥轉通知資料
            response_file = self.generate_response_file(request_data)

            # 根據Option1決定訊息
            option1 = fpcb98_request.option1
            query_type_name = self._get_query_type_name(option1)

            return APIResponse(
                success=True,
                message=f"FPC B98保管機構賣出撥轉通知資料-{query_type_name}收檔處理完成",
                data={
                    "tx_cod": fpcb98_request.tx_cod,
                    "brk_cod": fpcb98_request.brk_cod,
                    "broker_no": fpcb98_request.broker_no,
                    "custodian_no": fpcb98_request.custodian_no,
                    "stock_no": fpcb98_request.stock_no,
                    "option1": fpcb98_request.option1,
                    "query_type": query_type_name,
                    "processed_time": get_current_time().isoformat(),
                },
                file_path=response_file,
            )

        except Exception as e:
            logger.error(f"FPC B98處理失敗: {str(e)}")
            return APIResponse(success=False, message=f"FPC B98處理失敗: {str(e)}")

    def _get_query_type_name(self, option1: str) -> str:
        """根據Option1取得查詢類別名稱"""
        type_mapping = {"1": "保管機構查詢", "2": "證券商查詢"}
        return type_mapping.get(option1, f"未知查詢類別({option1})")

    def _get_format_name(self, option1: str) -> str:
        """根據Option1取得格式名稱"""
        # B98根據查詢類別命名格式
        option1_map = {"1": "custodian_query", "2": "broker_query"}
        return option1_map.get(option1, "custodian_query")

    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        """
        使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案並重新命名
        FPC B98 檔案命名格式：brkid_filecode_yyyymmdd_option1_SN
        """
        try:
            logger.info("開始使用新的檔案處理邏輯：從 resources/dynamic 抓取預設檔案 (FPC B98)")

            # 使用檔案匹配服務處理整個流程
            zip_file_path = self.file_matcher.process_file_request(request_data)

            if zip_file_path:
                logger.info(f"FPC B98回應檔案已生成: {zip_file_path}")
                return zip_file_path
            else:
                logger.error("檔案處理失敗，生成錯誤XML檔案")
                return self._generate_error_file(request_data, "找不到匹配的檔案或檔案處理失敗")

        except Exception as e:
            logger.error(f"FPC B98檔案生成失敗: {str(e)}")
            # 生成錯誤XML檔案
            return self._generate_error_file(request_data, str(e))

    def _generate_error_file(self, request_data: Dict[str, Any], error_message: str) -> Optional[str]:
        """生成錯誤XML檔案"""
        try:
            # 取得TDCC命名參數
            participant_code = request_data.get("brk_cod", "1480")
            transaction_code = "B98"
            option1 = request_data.get("option1", "1")
            # FPC B98檔名格式：參加人_交易代號_日期_option1_序號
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

            logger.error(f"FPC B98錯誤檔案已生成: {xml_file_path}")
            return xml_file_path

        except Exception as e:
            logger.error(f"FPC B98錯誤檔案生成失敗: {str(e)}")
            return None
