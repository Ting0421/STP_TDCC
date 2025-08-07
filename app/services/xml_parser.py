from typing import Any, Dict, Optional

from loguru import logger
from lxml import etree

from app.models.xml_models import (
    BlueStarHeader,
    FPC165Request,
    FPC167Request,
    FPC180Request,
    FPC182Request,
    FPC185Request,
    FPC374Request,
    FPC781Request,
    FPCB02Request,
    FPCK17Request,
    FPCB98Request,
    FPCA68Request,
)


class XMLParserService:
    def __init__(self):
        self.namespace = "http://www.cedar.com.tw/bluestar/"

    def parse_xml(self, xml_content: str) -> Dict[str, Any]:
        try:
            root = etree.fromstring(xml_content.encode("utf-8"))

            # 調試：顯示所有子元素（開發模式）
            # logger.debug("XML結構調試:")
            # for child in root:
            #     logger.debug(f"  標籤: {child.tag}, 文本: {child.text}")

            # 解析標頭資訊
            header = self._parse_header(root)

            # 取得業務訊息代碼 (考慮命名空間和不同的標籤名稱)
            autoftpfun_element = None

            # 嘗試不同的標籤名稱和命名空間組合
            possible_tags = [
                ".//{http://www.cedar.com.tw/bluestar/}autoftpfun",
                ".//{http://www.cedar.com.tw/bluestar/}AutoFtpFun",
                ".//{http://www.cedar.com.tw/bluestar/}AUTOFTPFUN",
                ".//autoftpfun",
                ".//AutoFtpFun",
                ".//AUTOFTPFUN",
                ".//Header/AUTOFTPFUN",
                ".//Header/autoftpfun",
                ".//Header/AutoFtpFun",
            ]

            for tag_path in possible_tags:
                autoftpfun_element = root.find(tag_path)
                if autoftpfun_element is not None:
                    break

            autoftpfun = autoftpfun_element.text if autoftpfun_element is not None else ""

            logger.info(f"解析到業務訊息代碼: '{autoftpfun}'")

            # 根據業務代碼選擇對應的解析器
            if autoftpfun == "165F_FTP":
                result = self._parse_fpc165(root, header)
                return result.__dict__
            if autoftpfun == "167F_FTP":
                result = self._parse_fpc167(root, header)
                return result.__dict__
            if autoftpfun == "180F_FTP":
                result = self._parse_fpc180(root, header)
                return result.__dict__
            if autoftpfun == "182F_FTP":
                result = self._parse_fpc182(root, header)
                return result.__dict__
            if autoftpfun == "185F_FTP":
                result = self._parse_fpc185(root, header)
                return result.__dict__
            if autoftpfun == "374F_FTP":
                result = self._parse_fpc374(root, header)
                return result.__dict__
            if autoftpfun == "781F_FTP":
                result = self._parse_fpc781(root, header)
                return result.__dict__
            if autoftpfun == "B02F_FTP":
                result = self._parse_fpcB02(root, header)
                return result.__dict__
            if autoftpfun == "K17F_FTP":
                result = self._parse_fpcK17(root, header)
                return result.__dict__
            if autoftpfun == "B98F_FTP":
                result = self._parse_fpcB98(root, header)
                return result.__dict__
            if autoftpfun == "A68F_FTP":
                result = self._parse_fpcA68(root, header)
                return result.__dict__

            raise ValueError(f"不支援的業務訊息代碼: {autoftpfun}")

        except Exception as e:
            logger.error(f"XML解析錯誤: {str(e)}")
            raise

    def _parse_header(self, root) -> BlueStarHeader:
        return BlueStarHeader(
            msg_name=root.get("MsgName", "Auto_FTP"),
            xmlns=root.get("xmlns", "http://www.cedar.com.tw/bluestar/"),
            rq_uid=root.get("RqUid", ""),
            app=root.get("App", "XML"),
        )

    def _parse_fpc165(self, root, header: BlueStarHeader) -> FPC165Request:
        # 取得 StockNo，如果為空則預設為 "999999" (表示全部)
        stock_no = self._get_text(root, "StockNo")
        if not stock_no or stock_no.strip() == "":
            stock_no = "999999"

        return FPC165Request(
            header=header,
            autoftpfun=self._get_text(root, "autoftpfun") or self._get_text(root, "AutoFtpFun") or "165F_FTP",
            tx_cod=self._get_text(root, "TxCod") or "165",
            brk_cod=self._get_text(root, "BrkCod") or "",
            broker_no_len=self._get_text(root, "BrokerNoLen") or "04",
            broker_no=self._get_text(root, "BrokerNo") or "",
            stock_no_len=self._get_text(root, "StockNoLen") or "06",
            stock_no=stock_no,
            option1_len=self._get_text(root, "Option1Len") or "01",
            option1=self._get_text(root, "Option1") or "0",
            option2_len=self._get_text(root, "Option2Len") or "01",
            option2=self._get_text(root, "Option2") or "0",
            file_no=self._get_text(root, "FileNo") or "000000",
        )

    def _parse_fpc167(self, root, header: BlueStarHeader) -> FPC167Request:
        return FPC167Request(
            header=header,
            autoftpfun=self._get_text(root, "autoftpfun") or self._get_text(root, "AutoFtpFun") or "167F_FTP",
            tx_cod=self._get_text(root, "TxCod") or "167",
            brk_cod=self._get_text(root, "BrkCod") or "",
            broker_no_len=self._get_text(root, "BrokerNoLen") or "04",
            broker_no=self._get_text(root, "BrokerNo") or "0001",
            stock_no_start_len=self._get_text(root, "StockNoStartLen") or "06",
            stock_no_start=self._get_text(root, "StockNoStart") or "000000",
            stock_no_end_len=self._get_text(root, "StockNoEndLen") or "06",
            stock_no_end=self._get_text(root, "StockNoEnd") or "999999",
            inq_txn_id_len=self._get_text(root, "InqTxnIdLen") or "04",
            inq_txn_id=self._get_text(root, "InqTxnId") or "0000",
            inq_date_len=self._get_text(root, "InqDateLen") or "08",
            inq_date=self._get_text(root, "InqDate") or "00000000",
            option1_len=self._get_text(root, "Option1Len") or "01",
            option1=self._get_text(root, "Option1") or "0",
            stock_kind_len=self._get_text(root, "StockKindLen") or "01",
            stock_kind=self._get_text(root, "StockKind") or "0",
            file_no=self._get_text(root, "FileNo") or "000000",
        )

    def _parse_fpc180(self, root, header: BlueStarHeader) -> FPC180Request:
        # 取得 StockNo，如果為空則預設為 "999999" (表示全部)
        stock_no = self._get_text(root, "STOCK_NO") or self._get_text(root, "StockNo")
        if not stock_no or stock_no.strip() == "":
            stock_no = "999999"

        return FPC180Request(
            header=header,
            autoftpfun=self._get_text(root, "AUTOFTPFUN") or self._get_text(root, "AutoFtpFun") or "180F_FTP",
            tx_cod=self._get_text(root, "TX_COD") or self._get_text(root, "TxCod") or "180",
            brk_cod=self._get_text(root, "BRK_COD") or self._get_text(root, "BrkCod") or "1480",
            broker_no_len=self._get_text(root, "BROKER_NO_LEN") or self._get_text(root, "BrokerNoLen") or "04",
            broker_no=self._get_text(root, "BROKER_NO") or self._get_text(root, "BrokerNo") or "001",
            stock_no_len=self._get_text(root, "STOCK_NO_LEN") or self._get_text(root, "StockNoLen") or "06",
            stock_no=stock_no,
            option1_len=self._get_text(root, "OPTION1_LEN") or self._get_text(root, "Option1Len") or "01",
            option1=self._get_text(root, "OPTION1") or self._get_text(root, "Option1") or "0",
            option2_len=self._get_text(root, "OPTION2_LEN") or self._get_text(root, "Option2Len") or "01",
            option2=self._get_text(root, "OPTION2") or self._get_text(root, "Option2") or "0",
            file_no=self._get_text(root, "FILE_NO") or self._get_text(root, "FileNo") or "000000",
        )

    def _get_text(self, root, tag_name: str) -> Optional[str]:
        # 嘗試不同的標籤名稱和命名空間組合
        possible_tags = [
            f".//{{{self.namespace}}}{tag_name}",  # 命名空間 + 原始
            f".//{{{self.namespace}}}{tag_name.title()}",  # 命名空間 + 首字母大寫
            f".//{{{self.namespace}}}{tag_name.upper()}",  # 命名空間 + 全大寫
            f".//{{{self.namespace}}}{tag_name.lower()}",  # 命名空間 + 全小寫
            f".//{tag_name}",  # 原始名稱
            f".//{tag_name.title()}",  # 首字母大寫
            f".//{tag_name.upper()}",  # 全大寫
            f".//{tag_name.lower()}",  # 全小寫
        ]

        for tag_path in possible_tags:
            element = root.find(tag_path)
            if element is not None:
                # 處理空標籤的情況
                text_value = element.text if element.text is not None else ""
                # logger.debug(f"找到標籤 {tag_name} 使用路徑: {tag_path}, 值: '{text_value}'")
                return text_value

        # logger.warning(f"未找到標籤: {tag_name}")
        return ""

    def _parse_fpc182(self, root, header: BlueStarHeader) -> FPC182Request:
        return FPC182Request(
            header=header,
            autoftpfun=self._get_text(root, "autoftpfun") or self._get_text(root, "AutoFtpFun") or "182F_FTP",
            tx_cod=self._get_text(root, "TxCod") or "182",
            brk_cod=self._get_text(root, "BrkCod") or "",
            broker_no_len=self._get_text(root, "BrokerNoLen") or "04",
            broker_no=self._get_text(root, "BrokerNo") or "0001",
            stock_no_len=self._get_text(root, "StockNoLen") or "06",
            stock_no=self._get_text(root, "StockNo") or "999999",
            option1_len=self._get_text(root, "Option1Len") or "01",
            option1=self._get_text(root, "Option1") or "0",
            file_no=self._get_text(root, "FileNo") or "000000",
        )

    def _parse_fpc185(self, root, header: BlueStarHeader) -> FPC185Request:
        return FPC185Request(
            header=header,
            autoftpfun=self._get_text(root, "autoftpfun") or self._get_text(root, "AutoFtpFun") or "185F_FTP",
            tx_cod=self._get_text(root, "TxCod") or "185",
            brk_cod=self._get_text(root, "BrkCod") or "",
            broker_no_len=self._get_text(root, "BrokerNoLen") or "04",
            broker_no=self._get_text(root, "BrokerNo") or "0001",
            stock_no_len=self._get_text(root, "StockNoLen") or "06",
            stock_no=self._get_text(root, "StockNo") or "999999",
            option1_len=self._get_text(root, "Option1Len") or "01",
            option1=self._get_text(root, "Option1") or "1",
            option2_len=self._get_text(root, "Option2Len") or "01",
            option2=self._get_text(root, "Option2") or "0",
            file_no=self._get_text(root, "FileNo") or "000000",
        )

    def _parse_fpc374(self, root, header: BlueStarHeader) -> FPC374Request:
        return FPC374Request(
            header=header,
            autoftpfun=self._get_text(root, "autoftpfun") or self._get_text(root, "AutoFtpFun") or "374F_FTP",
            tx_cod=self._get_text(root, "TxCod") or "374",
            brk_cod=self._get_text(root, "BrkCod") or "",
            broker_no_len=self._get_text(root, "BrokerNoLen") or "04",
            broker_no=self._get_text(root, "BrokerNo") or "0001",
            stock_no_len=self._get_text(root, "StockNoLen") or "06",
            stock_no=self._get_text(root, "StockNo") or "999999",
            take_borrow_date_len=self._get_text(root, "TakeBorrowDateLen") or "08",
            take_borrow_date=self._get_text(root, "TakeBorrowDate") or "00000000",
            option1_len=self._get_text(root, "Option1Len") or "01",
            option1=self._get_text(root, "Option1") or "1",
            file_no=self._get_text(root, "FileNo") or "000000",
        )

    def _parse_fpc781(self, root, header: BlueStarHeader) -> FPC781Request:
        return FPC781Request(
            header=header,
            autoftpfun=self._get_text(root, "autoftpfun") or self._get_text(root, "AutoFtpFun") or "781F_FTP",
            tx_cod=self._get_text(root, "TxCod") or "781",
            brk_cod=self._get_text(root, "BrkCod") or "",
            broker_no_len=self._get_text(root, "BrokerNoLen") or "04",
            broker_no=self._get_text(root, "BrokerNo") or "0001",
            stock_no_len=self._get_text(root, "StockNoLen") or "06",
            stock_no=self._get_text(root, "StockNo") or "999999",
            option1_len=self._get_text(root, "Option1Len") or "01",
            option1=self._get_text(root, "Option1") or "0",
            file_no=self._get_text(root, "FileNo") or "000000",
        )

    def _parse_fpcB02(self, root, header: BlueStarHeader) -> FPCB02Request:
        return FPCB02Request(
            header=header,
            autoftpfun=self._get_text(root, "autoftpfun") or self._get_text(root, "AutoFtpFun") or "B02F_FTP",
            tx_cod=self._get_text(root, "TxCod") or "B02",
            brk_cod=self._get_text(root, "BrkCod") or "",
            broker_no_len=self._get_text(root, "BrokerNoLen") or "04",
            broker_no=self._get_text(root, "BrokerNo") or "0001",
            match_date_len=self._get_text(root, "MatchDateLen") or "07",
            match_date=self._get_text(root, "MatchDate") or "0000000",
            option1_len=self._get_text(root, "Option1Len") or "01",
            option1=self._get_text(root, "Option1") or "0",
            send_time_len=self._get_text(root, "SendTimeLen") or "06",
            send_time=self._get_text(root, "SendTime") or "000000",
            option2_len=self._get_text(root, "Option2Len") or "01",
            option2=self._get_text(root, "Option2") or "1",
            file_no=self._get_text(root, "FileNo") or "000001",
        )

    def _parse_fpcK17(self, root, header: BlueStarHeader) -> FPCK17Request:
        return FPCK17Request(
            header=header,
            autoftpfun=self._get_text(root, "autoftpfun") or self._get_text(root, "AutoFtpFun") or "K17F_FTP",
            tx_cod=self._get_text(root, "TxCod") or "K17",
            brk_cod=self._get_text(root, "BrkCod") or "",
            broker_no_len=self._get_text(root, "BrokerNoLen") or "04",
            broker_no=self._get_text(root, "BrokerNo") or "9999",
            match_date_len=self._get_text(root, "MatchDateLen") or "07",
            match_date=self._get_text(root, "MatchDate") or "0000000",
            custodian_no_len=self._get_text(root, "CustodianNoLen") or "04",
            custodian_no=self._get_text(root, "CustodianNo") or "9999",
            inq_type_len=self._get_text(root, "InqTypeLen") or "01",
            inq_type=self._get_text(root, "InqType") or "1",
            option1_len=self._get_text(root, "Option1Len") or "01",
            option1=self._get_text(root, "Option1") or "0",
            file_no=self._get_text(root, "FileNo") or "000001",
        )

    def _parse_fpcB98(self, root, header: BlueStarHeader) -> FPCB98Request:
        return FPCB98Request(
            header=header,
            autoftpfun=self._get_text(root, "autoftpfun") or self._get_text(root, "AutoFtpFun") or "B98F_FTP",
            tx_cod=self._get_text(root, "TxCod") or "B98",
            brk_cod=self._get_text(root, "BrkCod") or "",
            broker_no_len=self._get_text(root, "BrokerNoLen") or "04",
            broker_no=self._get_text(root, "BrokerNo") or "0001",
            custodian_no_len=self._get_text(root, "CustodianNoLen") or "04",
            custodian_no=self._get_text(root, "CustodianNo") or "0000",
            stock_no_len=self._get_text(root, "StockNoLen") or "06",
            stock_no=self._get_text(root, "StockNo") or "999999",
            option1_len=self._get_text(root, "Option1Len") or "01",
            option1=self._get_text(root, "Option1") or "1",
            file_no=self._get_text(root, "FileNo") or "000001",
        )

    def _parse_fpcA68(self, root, header: BlueStarHeader) -> FPCA68Request:
        return FPCA68Request(
            header=header,
            autoftpfun=self._get_text(root, "autoftpfun") or self._get_text(root, "AutoFtpFun") or "A68F_FTP",
            tx_cod=self._get_text(root, "TxCod") or "A68",
            brk_cod=self._get_text(root, "BrkCod") or "",
            broker_no_len=self._get_text(root, "BrokerNoLen") or "04",
            broker_no=self._get_text(root, "BrokerNo") or "1480",
            option1_len=self._get_text(root, "Option1Len") or "01",
            option1=self._get_text(root, "Option1") or "1",
            file_no=self._get_text(root, "FileNo") or "000001",
        )
