import os
from typing import Any, Dict, Optional

from loguru import logger
from pydantic import ValidationError

from app.core.tdcc_error_handler import TDCCError, TDCCErrorHandler
from app.handlers.download.base_handler import BaseHandler
from app.models.base_xml_model import APIResponse
from app.models.download_xml_model import FPC165Request
from app.services.download_xml_template_manager import DownloadXMLTemplateManager
from app.services.file_matcher import FileMatcherService
from app.utils.tdcc_naming import TDCCNamingUtils


class FPC165Handler(BaseHandler):
    def __init__(self):
        super().__init__()
        self.file_matcher = FileMatcherService()
        self.function_code = "165F_FTP"

    def process_request(self, request_data: Dict[str, Any]) -> APIResponse:
        try:
            # 1. 驗證FPC165特定的option參數
            validation_error = self._validate_fpc165_options(request_data)
            if validation_error:
                return self.handle_typed_error(validation_error)

            # 2. 解析為強類型模型
            fpc165_request = FPC165Request(**request_data)

            # 3. 生成回應檔案 (保持延遲上傳邏輯)
            response_file = self.generate_response_file(request_data)

            if response_file:
                return self.handle_success(response_file)
            else:
                # 檔案生成失敗 → 系統錯誤
                error = TDCCErrorHandler.handle_system_error(
                    "檔案生成失敗", self.function_code, request_data.get("rq_uid")
                )
                return self.handle_typed_error(error)

        except ValidationError as e:
            # Pydantic驗證錯誤 → 欄位驗證失敗
            error = TDCCErrorHandler.handle_field_validation(
                "request_validation", str(e), self.function_code, request_data.get("rq_uid")
            )
            return self.handle_typed_error(error)
        except Exception as e:
            # 其他錯誤 → 系統錯誤
            logger.error(f"FPC165處理失敗: {str(e)}")
            error = TDCCErrorHandler.handle_system_error(
                f"FPC165處理失敗: {str(e)}", self.function_code, request_data.get("rq_uid")
            )
            return self.handle_typed_error(error)

    def _validate_fpc165_options(self, request_data: Dict[str, Any]) -> Optional[TDCCError]:
        """
        驗證FPC165的 option1/option2 參數。
        option1 (查詢類別): 1=存券交易日結單, 2=即時餘額
        option2 (證券類型): 1=股票, 2=債券, 3=受益憑證, 4=其他
        資源檔/DB 表組合：165_{option1}_{option2}，目前已存在 1_1, 1_2, 1_3, 1_4, 2_1, 2_3, 2_4
        """
        rq_uid = request_data.get("rq_uid")

        option1 = request_data.get("option1")
        if option1 and option1 not in ["1", "2"]:
            return TDCCErrorHandler.handle_field_validation(
                "option1", f"Invalid value: {option1}, expected 1 or 2", self.function_code, rq_uid
            )

        option2 = request_data.get("option2")
        if option2 and option2 not in ["1", "2", "3", "4"]:
            return TDCCErrorHandler.handle_field_validation(
                "option2", f"Invalid value: {option2}, expected 1~4", self.function_code, rq_uid
            )

        return None

    def generate_response_file(self, request_data: Dict[str, Any]) -> Optional[str]:
        """
        從 resources/dynamic 抓範本 → 依 stock_no 過濾 → 壓縮為 ZIP。
        stock_no = "999999" 或空 → 不過濾，輸出全部資料行。
        """
        try:
            stock_no = (request_data.get("stock_no") or "").strip()
            logger.info(f"FPC165 處理：stock_no={stock_no or '(空, 視同全部)'}")

            template_manager = DownloadXMLTemplateManager()
            target_filename = TDCCNamingUtils.generate_filename_from_template(
                request_data, self.function_code, template_manager, ""
            ).rsplit(".", 1)[0]
            logger.info(f"目標檔名: {target_filename}")

            matched_file = self.file_matcher.find_matching_file(target_filename)
            if not matched_file:
                return None

            txt_file_path = self.file_matcher.copy_and_rename_file(matched_file, target_filename)
            if not txt_file_path:
                return None

            if stock_no and stock_no != "999999":
                self._filter_by_stock_no(txt_file_path, stock_no)

            zip_file_path = self.file_matcher.create_zip_file(txt_file_path, target_filename)
            if not zip_file_path:
                return None

            try:
                os.remove(txt_file_path)
            except Exception as e:
                logger.warning(f"暫存 txt 清理失敗: {e}")

            logger.info(f"FPC165回應檔案已生成: {zip_file_path}")
            return zip_file_path

        except Exception as e:
            logger.error(f"FPC165檔案生成失敗: {str(e)}")
            return None

    def _filter_by_stock_no(self, txt_file_path: str, stock_no: str) -> None:
        """
        依 stock_no 過濾 165 檔案資料行。
        檔案格式：第一行為 header (保留)，第二行起為資料行；
        資料行 1-4 碼為 broker code，5-8 碼為 stock code。
        """
        with open(txt_file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        if len(lines) <= 1:
            return

        header = lines[0]
        data_lines = lines[1:]
        kept = [ln for ln in data_lines if len(ln) >= 8 and ln[4:8] == stock_no]
        logger.info(f"stock_no 過濾：{len(data_lines)} 筆 → {len(kept)} 筆 (target={stock_no})")

        with open(txt_file_path, "w", encoding="utf-8") as f:
            f.write(header)
            f.writelines(kept)
