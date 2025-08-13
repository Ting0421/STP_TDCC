import re
from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STP146Request


class STP146Handler(BaseUploadHandler):
    """STP146 開戶基本資料變更處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "146"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP146請求資料"""
        try:
            # 建立STP146請求模型進行基本驗證
            stp146_request = STP146Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stp146_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def _validate_business_logic(self, request: STP146Request) -> tuple[bool, str]:
        """驗證STP146業務邏輯"""
        # 驗證ChangeItem欄位（必須是指定的值）
        valid_change_items = ["03", "04", "05", "06", "07", "08", "09", "10", "13", "14", "15", "16", "17", "18"]
        if request.change_item not in valid_change_items:
            return False, f"變更項目代號必須是{', '.join(valid_change_items)}其中之一，目前值: {request.change_item}"

        # 根據不同的變更項目進行特定驗證
        return self._validate_change_item_specific_rules(request)

    def _validate_change_item_specific_rules(self, request: STP146Request) -> tuple[bool, str]:
        """根據變更項目代號進行特定驗證"""

        change_item = request.change_item
        change_data = request.change_data
        change_data2 = request.change_data2

        # 根據文件定義的驗證規則
        if change_item == "04":  # 出生日期
            if not re.match(r"^[01]\d{7}$", change_data):
                return False, "出生日期格式錯誤，應為8位數字，第一碼為民國前後註記(0:民國, 1:民國前)"

        elif change_item == "05":  # 電話號碼1
            if not re.match(r"^[0-9\-\(\)\+\s]+$", change_data):
                return False, "電話號碼1格式錯誤，應為半形數字及符號"

        elif change_item == "06":  # 戶名
            if len(change_data) > 50:
                return False, "戶名超過最大長度限制(50字)"
            if change_data2 and len(change_data2) > 50:
                return False, "戶名2超過最大長度限制(50字)"

        elif change_item == "07":  # 戶籍地址
            if len(change_data) > 39:
                return False, "戶籍地址超過最大長度限制(39字)"

        elif change_item == "08":  # 通訊地址
            if len(change_data) > 39:
                return False, "通訊地址超過最大長度限制(39字)"

        elif change_item == "09":  # 電話號碼2
            if not re.match(r"^[0-9\-\(\)\+\s]+$", change_data):
                return False, "電話號碼2格式錯誤，應為半形數字及符號"

        elif change_item == "10":  # 法定代理人
            if len(change_data) > 9:
                return False, "法定代理人超過最大長度限制(9字)"

        elif change_item == "14":  # 通訊郵遞區號
            if not re.match(r"^\d{3,5}$", change_data):
                return False, "通訊郵遞區號格式錯誤，應為3-5位數字"

        elif change_item == "17":  # 手機號碼
            if not re.match(r"^09\d{8}$", change_data):
                return False, "手機號碼格式錯誤，應為09開頭的10位數字"

        elif change_item == "18":  # 電子信箱
            if not re.match(r"^[\w\.-]+@[\w\.-]+\.[a-zA-Z]{2,}$", change_data):
                return False, "電子信箱格式錯誤"

        return True, ""

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP146上傳邏輯"""
        try:
            stp146_request = STP146Request(**request_data)

            # 處理開戶基本資料變更邏輯
            processing_result = self._process_account_change(stp146_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message()

            change_item_name = self._get_change_item_name(stp146_request.change_item)
            logger.info(f"STP146處理成功 - 帳號: {stp146_request.account_no}, 變更項目: {change_item_name}")

            return True, success_message

        except Exception as e:
            logger.error(f"STP146處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _process_account_change(self, request: STP146Request) -> tuple[bool, str]:
        """處理開戶基本資料變更邏輯"""
        try:
            # 記錄變更請求
            change_item_name = self._get_change_item_name(request.change_item)
            logger.info(f"開始處理開戶基本資料變更 - 帳號: {request.account_no}, 變更項目: {change_item_name}")

            # 根據文件，所有欄位只進行讀取，只對ChangeItem進行驗證
            self._log_processed_data(request, change_item_name)

            logger.info(f"開戶基本資料變更處理完成 - 帳號: {request.account_no}, 項目: {change_item_name}")

            return True, "開戶基本資料變更處理成功"

        except Exception as e:
            logger.error(f"開戶基本資料變更處理失敗: {str(e)}")
            return False, f"開戶基本資料變更處理失敗: {str(e)}"

    def _get_change_item_name(self, change_item: str) -> str:
        """取得變更項目名稱"""
        change_item_names = {
            "03": "戶別",
            "04": "出生日期",
            "05": "電話號碼1",
            "06": "戶名",
            "07": "戶籍地址",
            "08": "通訊地址",
            "09": "電話號碼2",
            "10": "法定代理人",
            "13": "證金代號",
            "14": "通訊郵遞區號",
            "15": "查詢密碼",
            "16": "款項帳號",
            "17": "手機號碼",
            "18": "電子信箱",
        }
        return change_item_names.get(change_item, f"項目{change_item}")

    def _get_success_message(self) -> str:
        """取得成功訊息，匹配模板中定義的訊息"""
        return "開戶基本資料變更處理成功"

    def _log_processed_data(self, request: STP146Request, change_item_name: str) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STP146 開戶基本資料變更 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"帳號: {request.account_no}")
        logger.info(f"變更項目: {change_item_name} ({request.change_item})")
        logger.info(f"變更後資料: {request.change_data}")

        if request.change_data2:
            logger.info(f"變更後資料2: {request.change_data2}")

        logger.info("=== 資料變更處理完成 ===")
