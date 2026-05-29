from typing import Optional

from pydantic import BaseModel, Field


class BlueStarDownloadHeader(BaseModel):
    msg_name: str = Field(default="Auto_FTP")
    xmlns: str = Field(default="http://www.cedar.com.tw/bluestar/")
    rq_uid: str = Field(description="通用唯一識別碼 (UUID)")
    app: str = Field(default="XML")


class BaseFPCRequest(BaseModel):
    header: BlueStarDownloadHeader
    autoftpfun: str = Field(description="業務訊息代碼")
    tx_cod: str = Field(description="交易代號")
    brk_cod: str = Field(description="參加人代號")
    broker_no_len: str = Field(description="證商代號長度(16進制)")
    broker_no: str = Field(description="證商代號")
    file_no: Optional[str] = Field(default=None, description="檔案編號")


class FPC165Request(BaseFPCRequest):
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(default="999999", description="證券代號, 999999表全部")
    option1_len: str = Field(default="01", description="查詢類別長度(16進制)")
    option1: str = Field(default="1", description="查詢類別")
    option2_len: str = Field(default="01", description="證券類型長度(16進制)")
    option2: str = Field(default="1", description="證券類型")


class FPC167Request(BaseFPCRequest):
    stock_no_start_len: str = Field(default="06", description="起始證券代號長度(16進制)")
    stock_no_start: str = Field(default="000000", description="起始證券代號")
    stock_no_end_len: str = Field(default="06", description="結束證券代號長度(16進制)")
    stock_no_end: str = Field(default="999999", description="結束證券代號")
    inq_txn_id_len: str = Field(default="04", description="查詢交易序號長度(16進制)")
    inq_txn_id: str = Field(default="0000", description="查詢交易序號")
    inq_date_len: str = Field(default="08", description="查詢日期長度(16進制)")
    inq_date: str = Field(default="00000000", description="查詢日期(YYYYMMDD)")
    option1_len: str = Field(default="01", description="查詢類別長度(16進制)")
    option1: str = Field(
        default="0",
        description="查詢類別: 0=證商撥轉,1=集保轉帳,2=證券轉出,3=收購轉帳,7=限制轉讓證券解除限制明細",
    )
    stock_kind_len: str = Field(default="01", description="證券類別長度(16進制)")
    stock_kind: str = Field(default="0", description="證券類別")


class FPC180Request(BaseFPCRequest):
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(default="999999", description="證券代號, 999999表全部")
    option1_len: str = Field(default="01", description="市場別長度(16進制)")
    option1: str = Field(default="0", description="市場別: 0=上市,1=上櫃")


class FPC182Request(BaseFPCRequest):
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(default="999999", description="證券代號, 999999表全部")
    option1_len: str = Field(default="01", description="市場別長度(16進制)")
    option1: str = Field(default="0", description="市場別: 0=集中市場,1=櫃檯市場")


class FPC185Request(BaseFPCRequest):
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(default="999999", description="證券代號, 999999表全部")
    option1_len: str = Field(default="01", description="交易類型長度(16進制)")
    option1: str = Field(default="1", description="交易類型: 1=一般-新台幣,2=一般-外幣,4=證金/天然災害標購")
    option2_len: str = Field(default="01", description="市場別長度(16進制)")
    option2: str = Field(default="0", description="市場別: 0=上市,1=上櫃,2=興櫃")


class FPC374Request(BaseFPCRequest):
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(default="999999", description="證券代號, 999999表全部")
    take_borrow_date_len: str = Field(default="08", description="借出期間長度(16進制)")
    take_borrow_date: str = Field(default="00000000", description="借出期間(YYYYMMDD), 00000000表不限制")
    option1_len: str = Field(default="01", description="查詢類型長度(16進制)")
    option1: str = Field(
        default="1", description="查詢類型: 1=借券查詢,2=借出查詢,5=借貸證券借出查詢,6=借貸證券借入查詢"
    )


class FPC781Request(BaseFPCRequest):
    custodian_no_len: str = Field(default="04", description="保管機構代號長度(16進制)")
    custodian_no: str = Field(default="0000", description="保管機構代號")
    option1_len: str = Field(default="01", description="查詢類型長度(16進制)")
    option1: str = Field(default="0", description="查詢類型: 0=全部,1=款項,2=證券")


class FPC783Request(BaseFPCRequest):
    custodian_no_len: str = Field(default="04", description="保管機構代號長度(16進制)")
    custodian_no: str = Field(default="0000", description="保管機構代號")
    option1_len: str = Field(default="01", description="類別長度(16進制)")
    option1: str = Field(default="0", description="類別: 0=全部,1=款項,2=證券")


class FPCB02Request(BaseFPCRequest):
    match_date_len: str = Field(default="07", description="成交日期長度(16進制)")
    match_date: str = Field(default="0000000", description="成交日期")
    option1_len: str = Field(default="01", description="查詢類別長度(16進制)")
    option1: str = Field(default="0", description="查詢類別: 0=傳送成功資料")
    send_time_len: str = Field(default="06", description="傳送起始時間長度(16進制)")
    send_time: str = Field(default="000000", description="傳送起始時間(限查詢類別<1>使用)")
    option2_len: str = Field(default="01", description="幣別長度(16進制)")
    option2: str = Field(default="1", description="幣別: 1=新台幣")


class FPCK17Request(BaseFPCRequest):
    match_date_len: str = Field(default="07", description="成交日期長度(16進制)")
    match_date: str = Field(default="0000000", description="成交日期")
    custodian_no_len: str = Field(default="04", description="保管機構代號長度(16進制)")
    custodian_no: str = Field(default="9999", description="保管機構代號(9999表全部)")
    inq_type_len: str = Field(default="01", description="查詢類別長度(16進制)")
    inq_type: str = Field(default="1", description="查詢類別: 1=保管機構, 2=證券商")
    option1_len: str = Field(default="01", description="確認類別長度(16進制)")
    option1: str = Field(default="0", description="確認類別: 0=全部, 1=已完成, 2=未完成, 3=未預撥, 4=未通知")


class FPCB98Request(BaseFPCRequest):
    custodian_no_len: str = Field(default="04", description="保管機構代號長度(16進制)")
    custodian_no: str = Field(default="0000", description="保管機構代號")
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(default="999999", description="證券代號(999999表全部)")
    option1_len: str = Field(default="01", description="查詢類別長度(16進制)")
    option1: str = Field(default="1", description="查詢類別: 1=保管機構查詢, 2=證券商查詢")


class FPCA68Request(BaseFPCRequest):
    option1_len: str = Field(default="01", description="查詢類別長度(16進制)")
    option1: str = Field(default="1", description="查詢類別: 1=以帳號列印全部資料, 3=列印興櫃股票全部資料")


class FPCB99Request(BaseFPCRequest):
    custodian_no_len: str = Field(default="04", description="保管機構代號長度(16進制)")
    custodian_no: str = Field(default="0000", description="保管機構代號")
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(default="999999", description="證券代號")
    option1_len: str = Field(default="01", description="查詢類別長度(16進制)")
    option1: str = Field(default="1", description="查詢類別: 1=保管機構查詢, 2=證券商查詢")


class FPCB76Request(BaseFPCRequest):
    # B76-鉅額、拍賣/一般標購、證金/天然災害標購交易明細收檔
    # 證券代號固定 999999，XML 不送 StockNo 標記（依 FPC_B76 標準規範）
    match_date_len: str = Field(default="07", description="成交日期長度(16進制)")
    match_date: str = Field(default="0000000", description="成交日期")
    trade_type_len: str = Field(default="01", description="買賣別長度(16進制)")
    trade_type: str = Field(default="2", description="買賣別: 0=買, 1=賣, 2=全部")
    option1_len: str = Field(default="01", description="交易類別長度(16進制)")
    option1: str = Field(default="1", description="交易類別: 1=鉅額, 2=拍賣/一般標購, 3=證金/天然災害標購")
    option2_len: str = Field(default="01", description="市場別長度(16進制)")
    option2: str = Field(default="0", description="市場別: 0=集中, 1=櫃檯")
