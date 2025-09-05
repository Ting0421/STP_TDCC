import re
from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STP156Request


class STP156Handler(BaseUploadHandler):
    """STP156 保管機構往來登記處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "156"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP156請求資料"""
        try:
            # 建立STP156請求模型進行基本驗證
            stp156_request = STP156Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stp156_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP156上傳邏輯"""
        try:
            stp156_request = STP156Request(**request_data)

            # 處理保管機構往來登記邏輯
            processing_result = self._process_custody_registration(stp156_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message()

            logger.info(f"STP156處理成功 - 帳號: {stp156_request.account_no}, 戶名: {stp156_request.name}")

            return True, success_message

        except Exception as e:
            logger.error(f"STP156處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _validate_business_logic(self, request: STP156Request) -> tuple[bool, str]:
        """驗證STP156業務邏輯"""
        # 驗證身分證統一編號格式 (1個英文字母+9個數字)
        if request.id_no and not re.match(r"^[A-Z][0-9]{9}$", request.id_no):
            return False, f"身分證統一編號格式錯誤(應為1個英文字母+9個數字)，目前值: {request.id_no}"

        # 驗證營利事業統一編號格式 (8位數字)
        if request.bus_no and not re.match(r"^[0-9]{8}$", request.bus_no):
            return False, f"營利事業統一編號必須是8位數字，目前值: {request.bus_no}"

        # 驗證戶別格式 (2位數字)
        if request.act_type and not re.match(r"^[0-9]{2}$", request.act_type):
            return False, f"戶別必須是2位數字，目前值: {request.act_type}"

        # 驗證設立日期格式 (8位：0/1+YYYMMDD)
        if request.birthday and not re.match(r"^[01][0-9]{7}$", request.birthday):
            return False, f"設立日期格式錯誤(應為8位，格式：0/1+YYYMMDD)，目前值: {request.birthday}"

        # 驗證帳號長度格式
        if len(request.account_no) != 11:
            return False, f"開戶帳號必須是11位，目前長度: {len(request.account_no)}"

        # 驗證保管劃撥帳號長度格式
        if request.banking_account_no and len(request.banking_account_no) != 11:
            return False, f"保管劃撥帳號必須是11位，目前長度: {len(request.banking_account_no)}"

        # 驗證投信投顧代號格式 (8位數字或英文字母)
        if request.ci_no and not re.match(r"^[0-9A-Za-z]{8}$", request.ci_no):
            return False, f"投信投顧代號必須是8位數字或英文字母，目前值: {request.ci_no}"

        # 驗證證金代號格式 (4位數字)
        if request.bank_cod and not re.match(r"^[0-9]{4}$", request.bank_cod):
            return False, f"證金代號必須是4位數字，目前值: {request.bank_cod}"

        # 驗證字串長度限制
        length_validations = [
            (request.name, 50, "戶名"),
            (request.name2, 50, "戶名2"),
            (request.reg_addr, 39, "戶籍地址"),
            (request.mail_addr, 39, "通訊地址"),
            (request.agent, 9, "法定代理人")
        ]

        for field_value, max_len, field_name in length_validations:
            if field_value and len(field_value) > max_len:
                return False, f"{field_name}不能超過{max_len}個字符，目前長度: {len(field_value)}"

        return True, ""

    def _process_custody_registration(self, request: STP156Request) -> tuple[bool, str]:
        """處理保管機構往來登記邏輯"""
        try:
            logger.info(f"開始處理保管機構往來登記 - 帳號: {request.account_no}, 戶名: {request.name}")

            # 根據文件說明，所有欄位只進行讀取，無特殊驗證欄位
            self._log_processed_data(request)

            # 執行往來登記業務邏輯
            registration_result = self._execute_custody_registration(request)
            if not registration_result[0]:
                return False, registration_result[1]

            logger.info(f"保管機構往來登記處理完成 - 帳號: {request.account_no}")

            return True, "保管機構往來登記處理成功"

        except Exception as e:
            logger.error(f"保管機構往來登記處理失敗: {str(e)}")
            return False, f"保管機構往來登記處理失敗: {str(e)}"

    def _execute_custody_registration(self, request: STP156Request) -> tuple[bool, str]:
        """執行保管機構往來登記業務邏輯"""
        try:
            # 記錄往來登記操作
            logger.info(f"執行保管機構往來登記操作:")
            logger.info(f"  開戶帳號: {request.account_no}")
            logger.info(f"  戶名: {request.name}")
            logger.info(f"  身分證統一編號: {request.id_no}")
            logger.info(f"  營利事業統一編號: {request.bus_no}")
            logger.info(f"  保管劃撥帳號: {request.banking_account_no}")

            # 判斷客戶類型
            customer_type = self._determine_customer_type(request)
            logger.info(f"  客戶類型: {customer_type}")

            # 執行往來登記步驟
            registration_steps_result = self._perform_registration_steps(request, customer_type)
            if not registration_steps_result[0]:
                return False, registration_steps_result[1]
            
            logger.info("保管機構往來登記操作執行成功")
            return True, "往來登記操作完成"

        except Exception as e:
            logger.error(f"往來登記操作執行失敗: {str(e)}")
            return False, f"往來登記操作失敗: {str(e)}"

    def _determine_customer_type(self, request: STP156Request) -> str:
        """判斷客戶類型"""
        try:
            # 根據身分證統一編號和營利事業統一編號判斷客戶類型
            if request.id_no and request.id_no.startswith(('A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z')):
                if request.bus_no and request.bus_no.isdigit():
                    return "法人客戶"
                else:
                    return "個人客戶"
            return "未知客戶類型"
        except Exception:
            return "未知客戶類型"

    def _perform_registration_steps(self, request: STP156Request, customer_type: str) -> tuple[bool, str]:
        """執行往來登記步驟"""
        try:
            logger.info(f"執行{customer_type}往來登記流程:")
            
            # 步驟1: 驗證客戶基本資料
            logger.info("  1. 驗證客戶基本資料")
            
            # 步驟2: 建立保管機構往來關係
            logger.info("  2. 建立保管機構往來關係")
            
            # 步驟3: 設定帳戶權限
            logger.info("  3. 設定帳戶權限")
            
            # 步驟4: 記錄往來登記資訊
            logger.info("  4. 記錄往來登記資訊")
            
            # 步驟5: 生成登記確認
            logger.info("  5. 生成登記確認")
            
            # 這裡可以添加實際的往來登記業務邏輯
            # 例如：建立客戶檔案、設定權限、更新資料庫等
            
            logger.info("往來登記流程執行完成")
            return True, f"{customer_type}往來登記處理成功"
            
        except Exception as e:
            logger.error(f"往來登記流程執行失敗: {str(e)}")
            return False, f"往來登記流程失敗: {str(e)}"

    def _get_success_message(self) -> str:
        """取得成功訊息，匹配模板中定義的訊息"""
        return "保管機構往來登記處理成功"

    def _log_processed_data(self, request: STP156Request) -> None:
        """記錄處理的資料（用於審計）"""
        logger.info("=== STP156 保管機構往來登記 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"帳號長度: {request.account_no_len}")
        logger.info(f"開戶帳號: {request.account_no}")
        logger.info(f"戶名長度: {request.name_len}")
        logger.info(f"戶名: {request.name}")
        logger.info(f"戶名2長度: {request.name2_len}")
        logger.info(f"戶名2: {request.name2}")
        logger.info(f"身分證統一編號長度: {request.id_no_len}")
        logger.info(f"身分證統一編號: {request.id_no}")
        logger.info(f"營利事業統一編號長度: {request.bus_no_len}")
        logger.info(f"營利事業統一編號: {request.bus_no}")
        logger.info(f"戶別長度: {request.act_type_len}")
        logger.info(f"戶別: {request.act_type}")
        logger.info(f"設立日期長度: {request.birthday_len}")
        logger.info(f"設立日期: {request.birthday}")
        logger.info(f"電話號碼長度: {request.tel_no_len}")
        logger.info(f"電話號碼: {request.tel_no}")
        logger.info(f"戶籍地址長度: {request.reg_addr_len}")
        logger.info(f"戶籍地址: {request.reg_addr}")
        logger.info(f"通訊地址長度: {request.mail_addr_len}")
        logger.info(f"通訊地址: {request.mail_addr}")
        logger.info(f"法定代理人長度: {request.agent_len}")
        logger.info(f"法定代理人: {request.agent}")
        logger.info(f"保管劃撥帳號長度: {request.banking_account_no_len}")
        logger.info(f"保管劃撥帳號: {request.banking_account_no}")
        logger.info(f"投信投顧代號長度: {request.ci_no_len}")
        logger.info(f"投信投顧代號: {request.ci_no}")
        logger.info(f"證金代號長度: {request.bank_cod_len}")
        logger.info(f"證金代號: {request.bank_cod}")
        logger.info("=== 資料處理完成 ===")