import re
from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STP140Request


class STP140Handler(BaseUploadHandler):
    """STP140 開戶基本資料建檔處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "140"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP140請求資料"""
        try:
            # 建立STP140請求模型進行基本驗證
            stp140_request = STP140Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stp140_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP140上傳邏輯"""
        try:
            stp140_request = STP140Request(**request_data)

            # 處理開戶基本資料建檔邏輯
            processing_result = self._process_account_opening(stp140_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message()

            logger.info(f"STP140處理成功 - 帳號: {stp140_request.account_no}, 戶名: {stp140_request.name}")

            return True, success_message

        except Exception as e:
            logger.error(f"STP140處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _validate_business_logic(self, request: STP140Request) -> tuple[bool, str]:
        """驗證STP140業務邏輯"""
        # 驗證ePassBook欄位
        if request.e_pass_book not in ["Y", "N"]:
            return False, f"開立手機存摺選項必須是Y或N，目前值: {request.e_pass_book}"

        # 當ePassBook為Y時，MobilePhone和eMail是必須的
        if request.e_pass_book == "Y":
            if not request.mobile_phone:
                return False, "當開立手機存摺為Y時，手機號碼為必輸欄位"

            if not request.e_mail:
                return False, "當開立手機存摺為Y時，電子信箱為必輸欄位"

            # 驗證手機號碼格式 (09開頭)
            if not request.mobile_phone.startswith("09") or len(request.mobile_phone) != 10:
                return False, f"手機號碼必須以09開頭且為10位數，目前值: {request.mobile_phone}"

            # 驗證電子信箱格式
            email_pattern = r"^[\w\.-]+@[\w\.-]+\.[a-zA-Z]{2,}$"
            if not re.match(email_pattern, request.e_mail):
                return False, f"電子信箱格式不正確，目前值: {request.e_mail}"

        return True, ""

    def _process_account_opening(self, request: STP140Request) -> tuple[bool, str]:
        """處理開戶基本資料建檔邏輯"""
        try:
            # 記錄開戶請求
            logger.info(f"開始處理開戶基本資料建檔 - 帳號: {request.account_no}, 戶名: {request.name}")

            # 根據文件，所有欄位只進行讀取，只對ePassBook進行驗證
            self._log_processed_data(request)

            logger.info(f"開戶基本資料建檔處理完成 - 帳號: {request.account_no}")

            return True, "開戶基本資料建檔處理成功"

        except Exception as e:
            logger.error(f"開戶基本資料建檔處理失敗: {str(e)}")
            return False, f"開戶基本資料建檔處理失敗: {str(e)}"

    def _get_success_message(self) -> str:
        """取得成功訊息，匹配模板中定義的訊息"""
        return "開戶基本資料建檔處理成功"

    def _log_processed_data(self, request: STP140Request) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STP140 開戶基本資料建檔 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"帳號: {request.account_no}")
        logger.info(f"戶名: {request.name}")
        logger.info(f"戶名2: {request.name2}")
        logger.info(f"身份證字號: {request.id_no}")
        logger.info(f"營利事業統一編號: {request.bus_no}")
        logger.info(f"戶別: {request.act_type}")
        logger.info(f"出生日期: {request.birthday}")
        logger.info(f"電話號碼: {request.tel_no}")
        logger.info(f"電話號碼2: {request.tel_no2}")
        logger.info(f"戶籍地址: {request.reg_addr}")
        logger.info(f"通訊地址: {request.mail_addr}")
        logger.info(f"郵遞區號: {request.zone}")
        logger.info(f"法定代理人: {request.agent}")
        logger.info(f"證金代號: {request.bank_cod}")
        logger.info(f"查詢密碼: {request.inq_pwd}")
        logger.info(f"款項帳號: {request.bank_act_no}")
        logger.info(f"投信投顧代號: {request.ci_no}")
        logger.info(f"手機號碼: {request.mobile_phone}")
        logger.info(f"電子信箱: {request.e_mail}")
        logger.info(f"開立手機存摺: {request.e_pass_book}")
        logger.info("=== 資料處理完成 ===")
