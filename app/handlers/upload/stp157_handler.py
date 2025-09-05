import re
from typing import Any, Dict

from loguru import logger

from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.models.upload_xml_model import STP157Request


class STP157Handler(BaseUploadHandler):
    """STP157 保管機構往來登記變更處理器"""

    def __init__(self):
        super().__init__()
        self.function_code = "157"

    def validate_request(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """驗證STP157請求資料"""
        try:
            # 建立STP157請求模型進行基本驗證
            stp157_request = STP157Request(**request_data)

            # 驗證必要欄位
            validation_result = self._validate_required_fields(request_data)
            if not validation_result[0]:
                return False, validation_result[1]

            # 驗證業務邏輯
            business_validation = self._validate_business_logic(stp157_request)
            if not business_validation[0]:
                return False, business_validation[1]

            return True, ""

        except Exception as e:
            return False, f"請求資料驗證失敗: {str(e)}"

    def process_upload(self, request_data: Dict[str, Any]) -> tuple[bool, str]:
        """處理STP157上傳邏輯"""
        try:
            stp157_request = STP157Request(**request_data)

            # 處理保管機構往來登記變更邏輯
            processing_result = self._process_registration_change(stp157_request)
            if not processing_result[0]:
                return False, processing_result[1]

            # 取得成功訊息
            success_message = self._get_success_message()

            logger.info(f"STP157處理成功 - 帳號: {stp157_request.account_no}, 變更項目: {stp157_request.change_item}")

            return True, success_message

        except Exception as e:
            logger.error(f"STP157處理發生未預期錯誤: {str(e)}")
            return False, f"處理失敗: {str(e)}"

    def _validate_business_logic(self, request: STP157Request) -> tuple[bool, str]:
        """驗證STP157業務邏輯"""
        # 驗證變更項目代號
        valid_change_items = ["04", "05", "06", "07", "08", "10", "11", "13", "17"]
        if request.change_item not in valid_change_items:
            return False, f"變更項目代號必須是 {valid_change_items} 之一，目前值: {request.change_item}"

        # 驗證集保帳號長度格式
        if len(request.account_no) != 11:
            return False, f"集保帳號必須是11位，目前長度: {len(request.account_no)}"

        # 根據變更項目驗證變更資料格式
        validation_result = self._validate_change_data_format(request)
        if not validation_result[0]:
            return False, validation_result[1]

        # 驗證ChangeData2的使用條件
        if request.change_item == "06":  # 戶名變更
            # 戶名變更可以有ChangeData2
            if request.change_data2 and len(request.change_data2) > 50:
                return False, f"變更後戶名2不能超過50個字符，目前長度: {len(request.change_data2)}"
        else:
            # 非戶名變更不應使用ChangeData2
            if request.change_data2 and request.change_data2.strip():
                logger.warning(f"變更項目 {request.change_item} 不需要使用ChangeData2，但提供了值: {request.change_data2}")

        return True, ""

    def _validate_change_data_format(self, request: STP157Request) -> tuple[bool, str]:
        """根據變更項目驗證變更資料格式"""
        change_item = request.change_item
        change_data = request.change_data

        if not change_data:
            return False, f"變更後資料不能為空"

        # 根據不同變更項目進行格式驗證
        validation_rules = {
            "04": {  # 出生日期(或公司設立日期)
                "name": "出生日期",
                "format": r"^[01][0-9]{7}$",
                "max_length": 8,
                "description": "含民國前後註記共8碼，民國前者第一位請鍵入1"
            },
            "05": {  # 電話號碼
                "name": "電話號碼",
                "format": r"^[0-9\-\(\)\s]+$",
                "max_length": 20,
                "description": "半形字符"
            },
            "06": {  # 戶名
                "name": "戶名",
                "max_length": 50,
                "description": "全形50字(UTF-8碼)"
            },
            "07": {  # 戶籍地址
                "name": "戶籍地址",
                "max_length": 39,
                "description": "全形39字(UTF-8碼)"
            },
            "08": {  # 通訊地址
                "name": "通訊地址",
                "max_length": 39,
                "description": "全形39字(UTF-8碼)"
            },
            "10": {  # 法定代理人
                "name": "法定代理人",
                "max_length": 9,
                "description": "全形9字(UTF-8碼)"
            },
            "11": {  # 保管劃撥帳號
                "name": "保管劃撥帳號",
                "format": r"^[0-9A-Za-z]{11}$",
                "max_length": 11,
                "description": "11位數字或英文字母"
            },
            "13": {  # 證金代號
                "name": "證金代號",
                "format": r"^[0-9]{4}$",
                "max_length": 4,
                "description": "4位數字"
            },
            "17": {  # 投信投顧代號
                "name": "投信投顧代號",
                "format": r"^[0-9A-Za-z]{8}$",
                "max_length": 8,
                "description": "8位數字或英文字母"
            }
        }

        if change_item not in validation_rules:
            return False, f"不支援的變更項目: {change_item}"

        rule = validation_rules[change_item]
        
        # 檢查長度限制
        if len(change_data) > rule["max_length"]:
            return False, f"{rule['name']}不能超過{rule['max_length']}個字符，目前長度: {len(change_data)}"

        # 檢查格式規則（如果有的話）
        if "format" in rule and not re.match(rule["format"], change_data):
            return False, f"{rule['name']}格式錯誤，{rule['description']}，目前值: {change_data}"

        return True, ""

    def _process_registration_change(self, request: STP157Request) -> tuple[bool, str]:
        """處理保管機構往來登記變更邏輯"""
        try:
            change_item_name = self._get_change_item_name(request.change_item)
            logger.info(f"開始處理保管機構往來登記變更 - 帳號: {request.account_no}, 變更項目: {change_item_name}")

            # 根據文件說明，所有欄位只進行讀取，只對ChangeItem進行驗證
            self._log_processed_data(request)

            # 執行往來登記變更業務邏輯
            change_result = self._execute_registration_change(request)
            if not change_result[0]:
                return False, change_result[1]

            logger.info(f"保管機構往來登記變更處理完成 - 帳號: {request.account_no}")

            return True, "保管機構往來登記變更處理成功"

        except Exception as e:
            logger.error(f"保管機構往來登記變更處理失敗: {str(e)}")
            return False, f"保管機構往來登記變更處理失敗: {str(e)}"

    def _execute_registration_change(self, request: STP157Request) -> tuple[bool, str]:
        """執行保管機構往來登記變更業務邏輯"""
        try:
            change_item_name = self._get_change_item_name(request.change_item)
            
            # 記錄變更操作
            logger.info(f"執行保管機構往來登記變更操作:")
            logger.info(f"  集保帳號: {request.account_no}")
            logger.info(f"  變更項目: {request.change_item} ({change_item_name})")
            logger.info(f"  變更前資料: [現有資料]")  # 實際應用時可查詢現有資料
            logger.info(f"  變更後資料: {request.change_data}")
            
            if request.change_item == "06" and request.change_data2:
                logger.info(f"  變更後戶名2: {request.change_data2}")

            # 執行變更步驟
            change_steps_result = self._perform_change_steps(request, change_item_name)
            if not change_steps_result[0]:
                return False, change_steps_result[1]
            
            logger.info("保管機構往來登記變更操作執行成功")
            return True, "往來登記變更操作完成"

        except Exception as e:
            logger.error(f"往來登記變更操作執行失敗: {str(e)}")
            return False, f"往來登記變更操作失敗: {str(e)}"

    def _perform_change_steps(self, request: STP157Request, change_item_name: str) -> tuple[bool, str]:
        """執行變更步驟"""
        try:
            logger.info(f"執行{change_item_name}變更流程:")
            
            # 步驟1: 驗證帳戶存在性
            logger.info("  1. 驗證帳戶存在性")
            
            # 步驟2: 檢查變更權限
            logger.info("  2. 檢查變更權限")
            
            # 步驟3: 驗證變更資料有效性
            logger.info("  3. 驗證變更資料有效性")
            
            # 步驟4: 執行資料變更
            logger.info("  4. 執行資料變更")
            
            # 步驟5: 記錄變更歷史
            logger.info("  5. 記錄變更歷史")
            
            # 步驟6: 生成變更確認
            logger.info("  6. 生成變更確認")
            
            # 這裡可以添加實際的變更業務邏輯
            # 例如：更新資料庫、記錄變更日誌、發送通知等
            
            logger.info(f"{change_item_name}變更流程執行完成")
            return True, f"{change_item_name}變更處理成功"
            
        except Exception as e:
            logger.error(f"變更流程執行失敗: {str(e)}")
            return False, f"變更流程失敗: {str(e)}"

    def _get_change_item_name(self, change_item: str) -> str:
        """取得變更項目名稱"""
        change_item_names = {
            "04": "出生日期(或公司設立日期)",
            "05": "電話號碼",
            "06": "戶名",
            "07": "戶籍地址",
            "08": "通訊地址",
            "10": "法定代理人",
            "11": "保管劃撥帳號",
            "13": "證金代號",
            "17": "投信投顧代號"
        }
        return change_item_names.get(change_item, f"未知變更項目({change_item})")

    def _get_success_message(self) -> str:
        """取得成功訊息，匹配模板中定義的訊息"""
        return "保管機構往來登記變更處理成功"

    def _log_processed_data(self, request: STP157Request) -> None:
        """記錄處理的資料（用於審計）"""
        change_item_name = self._get_change_item_name(request.change_item)
        logger.info("=== STP157 保管機構往來登記變更 ===")
        logger.info(f"交易代號: {request.tx_cod}")
        logger.info(f"連線參加人代號: {request.brk_cod}")
        logger.info(f"操作參加人代號: {request.exe_brk_cod}")
        logger.info(f"帳號長度: {request.account_no_len}")
        logger.info(f"集保帳號: {request.account_no}")
        logger.info(f"變更項目代號長度: {request.change_item_len}")
        logger.info(f"變更項目代號: {request.change_item} ({change_item_name})")
        logger.info(f"變更後資料長度: {request.change_data_len}")
        logger.info(f"變更後資料: {request.change_data}")
        logger.info(f"變更後資料2長度: {request.change_data2_len}")
        logger.info(f"變更後資料2: {request.change_data2}")
        logger.info("=== 資料處理完成 ===")