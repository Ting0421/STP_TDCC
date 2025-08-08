from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STPB01Request


class STPB01Handler(BaseUploadHandler):
    """STPB01 證券商買賣交割資料媒體傳送處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "B01"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STPB01請求資料"""
        try:
            # 建立STPB01請求模型進行基本驗證
            stpb01_request = STPB01Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stpb01_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def _validate_business_logic(self, request: STPB01Request) -> tuple[bool, str]:
        """驗證STPB01業務邏輯"""
        # 根據文件，所有欄位只進行讀取，沒有特殊驗證需求
        # 但我們仍進行基本的格式驗證

        # 驗證RecCnt (0~6)
        if request.rec_cnt not in ["0", "1", "2", "3", "4", "5", "6"]:
            return False, f"傳輸資料最大筆數必須是0~6其中之一，目前值: {request.rec_cnt}"

        # 驗證VerNo (00/01)
        if request.ver_no not in ["00", "01"]:
            return False, f"版本號必須是00或01，目前值: {request.ver_no}"

        # 驗證InpFld格式 (11位數字)
        if not request.inp_fld.isdigit() or len(request.inp_fld) != 11:
            return False, f"成交日期+證商代號必須是11位數字，目前值: {request.inp_fld}"

        return True, ""

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STPB01上傳邏輯"""
        try:
            stpb01_request = STPB01Request(**request_data)

            # 處理證券商買賣交割資料媒體傳送邏輯
            processing_result = self._process_data_transmission(stpb01_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message()

            record_count = self._get_record_count_description(stpb01_request.rec_cnt)
            logger.info(f"STPB01處理成功 - 參加人: {stpb01_request.brk_cod}, 記錄數: {record_count}")

            return True, success_message

        except Exception as e:
            logger.error(f"STPB01處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _process_data_transmission(self, request: STPB01Request) -> tuple[bool, str]:
        """處理證券商買賣交割資料媒體傳送邏輯"""
        try:
            # 記錄資料傳送請求
            record_desc = self._get_record_count_description(request.rec_cnt)
            version_desc = self._get_version_description(request.ver_no)

            logger.info(
                f"開始處理證券商買賣交割資料媒體傳送 - 參加人: {request.brk_cod}, 記錄數: {record_desc}, 版本: {version_desc}"
            )

            # 根據文件，所有欄位只進行讀取
            self._log_processed_data(request, record_desc, version_desc)

            # 判斷是否為結束傳輸
            if request.rec_cnt == "0":
                logger.info("檢測到結束傳輸信號(RecCnt=0)")

            logger.info(f"證券商買賣交割資料媒體傳送處理完成 - 參加人: {request.brk_cod}")

            return True, "證券商買賣交割資料媒體傳送處理成功"

        except Exception as e:
            logger.error(f"證券商買賣交割資料媒體傳送處理失敗: {str(e)}")
            return False, f"證券商買賣交割資料媒體傳送處理失敗: {str(e)}"

    def _get_record_count_description(self, rec_cnt: str) -> str:
        """取得記錄數描述"""
        if rec_cnt == "0":
            return "結束傳輸"
        else:
            return f"{rec_cnt}筆資料"

    def _get_version_description(self, ver_no: str) -> str:
        """取得版本描述"""
        version_names = {"00": "第一次傳輸", "01": "接續資料傳輸"}
        return version_names.get(ver_no, f"版本{ver_no}")

    def _get_success_message(self) -> str:
        """取得成功訊息，匹配模板中定義的訊息"""
        return "證券商買賣交割資料媒體傳送處理成功"

    def _log_processed_data(self, request: STPB01Request, record_desc: str, version_desc: str) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STPB01 證券商買賣交割資料媒體傳送 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"傳輸資料筆數: {record_desc}")
        logger.info(f"版本號: {version_desc}")
        logger.info(f"輸入欄位: {request.inp_fld}")

        # 檔案資料通常很長，只記錄前100個字符
        file_data_preview = request.file_dat[:100] + "..." if len(request.file_dat) > 100 else request.file_dat
        logger.info(f"檔案資料(前100字符): {file_data_preview}")

        logger.info("=== 資料傳送處理完成 ===")
