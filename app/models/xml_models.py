from typing import Any, Dict, Optional

from pydantic import BaseModel, Field

from app.utils.timezone import get_current_time


class BlueStarHeader(BaseModel):
    msg_name: str = Field(default="Auto_FTP")
    xmlns: str = Field(default="http://www.cedar.com.tw/bluestar/")
    rq_uid: str = Field(description="通用唯一識別碼 (UUID)")
    app: str = Field(default="XML")


class BlueStarUploadHeader(BaseModel):
    """Upload功能專用的Header"""
    msg_name: str = Field(description="功能代碼 (如: 140)")
    xmlns: str = Field(default="http://www.cedar.com.tw/bluestar/")
    rq_uid: str = Field(description="通用唯一識別碼 (UUID)")


class BaseFPCRequest(BaseModel):
    header: BlueStarHeader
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
    option1: str = Field(default="1", description="查詢類型: 1=借券查詢,2=借出查詢,5=借貸證券借出查詢,6=借貸證券借入查詢")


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


# Upload功能的基礎請求模型
class BaseUploadRequest(BaseModel):
    """Upload功能的基礎請求模型"""
    header: BlueStarUploadHeader
    tx_cod: str = Field(description="交易代號")
    brk_cod: str = Field(description="連線參加人代號")
    exe_brk_cod: str = Field(description="操作參加人代號")


class STP140Request(BaseUploadRequest):
    """STP140 開戶基本資料建檔請求"""
    account_no_len: str = Field(default="0B", description="帳號長度(16進制)")
    account_no: str = Field(description="帳號")
    name_len: str = Field(default="C8", description="戶名長度(16進制)")
    name: str = Field(description="戶名")
    name2_len: str = Field(default="C8", description="戶名2長度(16進制)")
    name2: str = Field(description="戶名2")
    id_no_len: str = Field(default="0A", description="身份證字號長度(16進制)")
    id_no: str = Field(description="身份證字號")
    bus_no_len: str = Field(default="08", description="營利事業統一編號長度(16進制)")
    bus_no: str = Field(description="營利事業統一編號")
    act_type_len: str = Field(default="02", description="戶別長度(16進制)")
    act_type: str = Field(description="戶別")
    birthday_len: str = Field(default="08", description="出生日期長度(16進制)")
    birthday: str = Field(description="出生日期")
    tel_no_len: str = Field(default="14", description="電話號碼長度(16進制)")
    tel_no: str = Field(description="電話號碼")
    tel_no2_len: str = Field(default="14", description="電話號碼2長度(16進制)")
    tel_no2: str = Field(description="電話號碼2")
    reg_addr_len: str = Field(default="9C", description="戶籍地址長度(16進制)")
    reg_addr: str = Field(description="戶籍地址")
    mail_addr_len: str = Field(default="9C", description="通訊地址長度(16進制)")
    mail_addr: str = Field(description="通訊地址")
    zone_len: str = Field(default="03", description="郵遞區號長度(16進制)")
    zone: str = Field(description="郵遞區號")
    agent_len: str = Field(default="24", description="法定代理人長度(16進制)")
    agent: str = Field(description="法定代理人")
    bank_cod_len: str = Field(default="04", description="證金代號長度(16進制)")
    bank_cod: str = Field(description="證金代號")
    inq_pwd_len: str = Field(default="04", description="查詢密碼長度(16進制)")
    inq_pwd: str = Field(description="查詢密碼")
    bank_act_no_len: str = Field(default="11", description="款項帳號長度(16進制)")
    bank_act_no: str = Field(description="款項帳號")
    ci_no_len: str = Field(default="08", description="投信投顧代號長度(16進制)")
    ci_no: str = Field(description="投信投顧代號")
    mobile_phone_len: str = Field(default="0A", description="手機號碼長度(16進制)")
    mobile_phone: str = Field(description="手機號碼")
    e_mail_len: str = Field(default="3C", description="電子信箱長度(16進制)")
    e_mail: str = Field(description="電子信箱")
    e_pass_book_len: str = Field(default="01", description="開立手機存摺長度(16進制)")
    e_pass_book: str = Field(description="開立手機存摺")


class STP146Request(BaseUploadRequest):
    """STP146 開戶基本資料變更請求"""
    account_no_len: str = Field(default="0B", description="帳號長度(16進制)")
    account_no: str = Field(description="帳號")
    change_item_len: str = Field(default="02", description="變更項目代號長度(16進制)")
    change_item: str = Field(description="變更項目代號")
    change_data_len: str = Field(default="C8", description="變更後資料長度(16進制)")
    change_data: str = Field(description="變更後資料")
    change_data2_len: str = Field(default="C8", description="變更後資料2長度(16進制)")
    change_data2: str = Field(description="變更後資料2")


class STP152Request(BaseUploadRequest):
    """STP152 證券圈存申請請求"""
    account_no_len: str = Field(default="0B", description="帳號長度(16進制)")
    account_no: str = Field(description="帳號")
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(description="證券代號")
    stk_shr_len: str = Field(default="0D", description="數額長度(16進制)")
    stk_shr: str = Field(description="數額")
    type_len: str = Field(default="01", description="交易類別長度(16進制)")
    type: str = Field(description="交易類別")


class STPB00Request(BaseUploadRequest):
    """STPB00 傳送資料清檔請求"""
    sender_no_len: str = Field(default="04", description="證券商代號長度(16進制)")
    sender_no: str = Field(description="證券商代號")
    clean_sender_no_len: str = Field(default="04", description="清除保管機構代號長度(16進制)")
    clean_sender_no: str = Field(default="", description="清除保管機構代號")
    act_ser_no_len: str = Field(default="07", description="清除交易帳號長度(16進制)")
    act_ser_no: str = Field(default="", description="清除交易帳號")
    record_no_len: str = Field(default="07", description="清除交易編號長度(16進制)")
    record_no: str = Field(default="", description="清除交易編號")
    remittance_date_len: str = Field(default="07", description="資料日期長度(16進制)")
    remittance_date: str = Field(description="資料日期(YYYMMDD)")
    oper_type_len: str = Field(default="01", description="清除檔案長度(16進制)")
    oper_type: str = Field(description="清除檔案(1=交割資料, 2=信用附檔資料)")


class STPB01Request(BaseUploadRequest):
    """STPB01 證券商買賣交割資料媒體傳送請求"""
    rec_cnt: str = Field(description="傳輸資料最大筆數(0~6)")
    ver_no: str = Field(description="版本號(00/01)")
    inp_fld: str = Field(description="成交日期+證商代號(11位)")
    file_dat: str = Field(description="檔案資料(每筆280位，以0D0A換行)")


class STP130Request(BaseUploadRequest):
    """STP130 存券匯撥請求"""
    out_account_no_len: str = Field(default="0B", description="匯出帳號長度(16進制)")
    out_account_no: str = Field(description="匯出方帳號")
    in_account_no_len: str = Field(default="0B", description="匯入帳號長度(16進制)")
    in_account_no: str = Field(description="匯入方帳號")
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(description="證券代號")
    stk_shr_len: str = Field(default="0F", description="數額長度(16進制)")
    stk_shr: str = Field(description="數額(整數13位+小數2位)")


class STP780Request(BaseUploadRequest):
    """STP780 證券商預收款券圈存/解圈通知請求"""
    account_no_len: str = Field(default="0B", description="帳號長度(16進制)")
    account_no: str = Field(description="證券商帳號")
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(default="", description="證券代號(類別為證券時必填)")
    type_len: str = Field(default="01", description="類別長度(16進制)")
    type: str = Field(description="類別(0=款項, 1=證券)")
    stk_shr_len: str = Field(default="0D", description="金額/股數長度(16進制)")
    stk_shr: str = Field(description="金額/股數(整數13位)")
    balance_type_len: str = Field(default="01", description="部位類別長度(16進制)")
    balance_type: str = Field(default="", description="部位類別(1=普通餘額, 2=借券餘額)")
    oper_type_len: str = Field(default="01", description="作業類別長度(16進制)")
    oper_type: str = Field(description="作業類別(1=圈存通知, 2=解圈通知)")
    record_no_len: str = Field(default="05", description="傳輸編號長度(16進制)")
    record_no: str = Field(default="", description="傳輸編號(非必輸)")


class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[Any, Any]] = None
    file_path: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: get_current_time().isoformat())
