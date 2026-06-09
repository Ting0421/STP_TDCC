from pydantic import BaseModel, Field


class BlueStarUploadHeader(BaseModel):
    """Upload功能專用的Header"""

    msg_name: str = Field(description="功能代碼 (如: 140)")
    xmlns: str = Field(default="http://www.cedar.com.tw/bluestar/")
    rq_uid: str = Field(description="通用唯一識別碼 (UUID)")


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


class STP153Request(BaseUploadRequest):
    """STP153 證券解圈請求"""

    account_no_len: str = Field(default="0B", description="帳號長度(16進制)")
    account_no: str = Field(description="帳號")
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(description="證券代號")
    stk_shr_len: str = Field(default="0D", description="數額長度(16進制)")
    stk_shr: str = Field(description="數額")
    type_len: str = Field(default="01", description="交易類別長度(16進制)")
    type: str = Field(description="交易類別")


class STP425Request(BaseUploadRequest):
    """STP425 借入餘額匯撥請求"""

    out_account_no_len: str = Field(default="0B", description="匯出帳號長度(16進制)")
    out_account_no: str = Field(description="匯出方帳號")
    in_account_no_len: str = Field(default="0B", description="匯入帳號長度(16進制)")
    in_account_no: str = Field(description="匯入方帳號")
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(description="證券代號")
    stk_shr_len: str = Field(default="0D", description="數額長度(16進制)")
    stk_shr: str = Field(description="數額")


class STP134Request(BaseUploadRequest):
    """STP134 保管機構客戶買進撥轉請求"""

    out_account_no_len: str = Field(default="0B", description="匯出帳號長度(16進制)")
    out_account_no: str = Field(description="匯出方帳號")
    in_account_no_len: str = Field(default="0B", description="匯入帳號長度(16進制)")
    in_account_no: str = Field(description="匯入方帳號")
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(description="證券代號")
    stk_shr_len: str = Field(default="0F", description="數額長度(16進制)")
    stk_shr: str = Field(description="數額(整數13位+小數2位)")


class STP155Request(BaseUploadRequest):
    """STP155 解約/未簽約帳戶註銷請求"""

    account_no_len: str = Field(default="0B", description="帳號長度(16進制)")
    account_no: str = Field(description="帳號")
    change_item_len: str = Field(default="01", description="作業類別長度(16進制)")
    change_item: str = Field(description="作業類別(1=解約, 2=未簽約帳號註銷)")


class STP156Request(BaseUploadRequest):
    """STP156 保管機構往來登記請求"""

    account_no_len: str = Field(default="0B", description="帳號長度(16進制)")
    account_no: str = Field(description="開戶帳號")
    name_len: str = Field(default="C8", description="戶名長度(16進制)")
    name: str = Field(description="戶名")
    name2_len: str = Field(default="C8", description="戶名2長度(16進制)")
    name2: str = Field(description="戶名2")
    id_no_len: str = Field(default="0A", description="身分證統一編號長度(16進制)")
    id_no: str = Field(description="身分證統一編號")
    bus_no_len: str = Field(default="08", description="營利事業統一編號長度(16進制)")
    bus_no: str = Field(description="營利事業統一編號")
    act_type_len: str = Field(default="02", description="戶別長度(16進制)")
    act_type: str = Field(description="戶別")
    birthday_len: str = Field(default="08", description="設立日期長度(16進制)")
    birthday: str = Field(description="設立日期")
    tel_no_len: str = Field(default="14", description="電話號碼長度(16進制)")
    tel_no: str = Field(description="電話號碼")
    reg_addr_len: str = Field(default="9C", description="戶籍地址長度(16進制)")
    reg_addr: str = Field(description="戶籍地址")
    mail_addr_len: str = Field(default="9C", description="通訊地址長度(16進制)")
    mail_addr: str = Field(description="通訊地址")
    agent_len: str = Field(default="24", description="法定代理人長度(16進制)")
    agent: str = Field(description="法定代理人")
    banking_account_no_len: str = Field(default="0B", description="保管劃撥帳號長度(16進制)")
    banking_account_no: str = Field(description="保管劃撥帳號")
    ci_no_len: str = Field(default="08", description="投信投顧代號長度(16進制)")
    ci_no: str = Field(description="投信投顧代號")
    bank_cod_len: str = Field(default="04", description="證金代號長度(16進制)")
    bank_cod: str = Field(description="證金代號")


class STP157Request(BaseUploadRequest):
    """STP157 保管機構往來登記變更請求"""

    account_no_len: str = Field(default="0B", description="帳號長度(16進制)")
    account_no: str = Field(description="集保帳號")
    change_item_len: str = Field(default="02", description="變更項目代號長度(16進制)")
    change_item: str = Field(description="變更項目代號")
    change_data_len: str = Field(default="C8", description="變更後資料長度(16進制)")
    change_data: str = Field(description="變更後資料")
    change_data2_len: str = Field(default="C8", description="變更後資料2長度(16進制)")
    change_data2: str = Field(description="變更後資料2(限變更戶名使用)")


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


class STP166Request(BaseUploadRequest):
    """STP166 存券交易日結資料總結請求"""

    broker_no_len: str = Field(default="04", description="證券商代號長度(16進制)")
    broker_no: str = Field(description="證券商代號")


class STP169Request(BaseUploadRequest):
    """STP169 存券交易日結資料總結重開請求"""

    broker_no_len: str = Field(default="04", description="證券商代號長度(16進制)")
    broker_no: str = Field(description="證券商代號")


class STP186Request(BaseUploadRequest):
    """STP186 交割清單資料總結請求"""

    broker_no_len: str = Field(default="04", description="證券商代號長度(16進制)")
    broker_no: str = Field(description="證券商代號")
    market_len: str = Field(default="01", description="市場別長度(16進制)")
    market: str = Field(description="市場別 0.集中 1.櫃檯 2.興櫃 9.集中+櫃檯")
    currency_len: str = Field(default="01", description="幣別長度(16進制)")
    currency: str = Field(description="幣別 0.新台幣 1.外幣 9.新台幣+外幣")


class STP189Request(BaseUploadRequest):
    """STP189 交割清單資料總結重開請求"""

    broker_no_len: str = Field(default="04", description="證券商代號長度(16進制)")
    broker_no: str = Field(description="證券商代號")
    market_len: str = Field(default="01", description="市場別長度(16進制)")
    market: str = Field(description="市場別 0.集中 1.櫃檯 2.興櫃")
    currency_len: str = Field(default="01", description="幣別長度(16進制)")
    currency: str = Field(description="幣別 0.新台幣 1.外幣")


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


class STPA50Request(BaseUploadRequest):
    """STPA50 賣出數額控管解除請求"""

    account_no_len: str = Field(default="0B", description="帳號長度(16進制)")
    account_no: str = Field(description="帳號")
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(description="證券代號")
    type_len: str = Field(default="01", description="解除類別長度(16進制)")
    type: str = Field(description="解除類別(0=一般部位, 1=借券部位)")
    stk_shr_len: str = Field(default="0D", description="數額長度(16進制)")
    stk_shr: str = Field(description="數額(整數13位)")
