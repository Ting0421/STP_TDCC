# TDCC 電文格式

## 電文格式

### 交易訊息格式結構 ( XML )

User To API。
使用 SOAP HEADER。

```xml
<?xml version="1.0" ?>
    <soap:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
                   xmlns:xsd="http://www.w3.org/2001/XMLSchema"
                   xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
        <soap:Body>
            <SubmitXmlSync xmlns="http://www.cedar.com.tw/bluestar/">
                <BlueStar MsgName="{作業代碼}">

                    "{查詢資料輸入區（依照各個作業代碼不同）}"

                </BlueStar>
            </SubmitXmlSync>
        </soap:Body>
    </soap:Envelope>
```

### 交易訊息格式檢核回覆

API To User。
使用 SOAP HEADER。
使用於: User 送出 download soap 後，API 回應的 requeset 訊息。

```xml
<?xml version="1.0" ?>
    <soap:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
                   xmlns:xsd="http://www.w3.org/2001/XMLSchema"
                   xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
        <soap:Body>
            <SubmitXmlSyncResponse xmlns="http://www.cedar.com.tw/bluestar/">
                <BlueStar xmlns="http://www.cedar.com.tw/bluestar/"
                          RqUid="{UUID}"
                          Status="{Status}">
                    <StatusCode>XXXX</StatusCode>
                    <Response>XXXX</Response>
                </BlueStar>
            </SubmitXmlSyncResponse>
        </soap:Body>
    </soap:Envelope>
```

欄位說明:

- StatusCode: 狀態代碼，"0" = 接受或變更成功其餘皆為錯誤。錯誤使用 : "1"。
- Response: 描述訊息。成功回覆 : "XML validation succeeded"。 失敗回覆: "XML validation failed. {失敗內容}"。

### 交易訊息回覆-成功

API To User。
使用 SOAP HEADER。
應用於: User 送出 upload soap 後，API 回覆內容。

```xml
<?xml version="1.0" ?>
    <soap:Envelope xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance"
                   xmlns:xsd="http://www.w3.org/2001/XMLSchema"
                   xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/">
        <soap:Body>
            <SubmitXmlSyncResponse xmlns="http://www.cedar.com.tw/bluestar/">
                <BlueStar MsgName="{作業代碼}"
                          xmlns="http://www.cedar.com.tw/bluestar/"
                          RqUid="{UUID}"
                          Status="{Status}">
                    <FMH>XX</FMH>
                    <PTION>XX</PTION>
                    <devicecode>XX</devicecode>
                    <TxnStatus>x</TxnStatus>
                    <Filler>XXXXXX</Filler>
                    <Date>yymmdd</Date>
                    <Time>hhmmss</Time>
                    <ExeBrkCod>xxxx</ExeBrkCod >
                    <TxnSeqNo>xxxxxxxxx</TxnSeqNo>
                    <TxCod>XXX</TxCod> 交易代號
                    <StkCod>xxxxxx</StkCod>
                    <OpMsg>XXXXX</<OpMsg>>
                </BlueStar>
            </SubmitXmlSyncResponse>
        </soap:Body>
    </soap:Envelope>
```

欄位說明:

- MsgName: 作業代碼，依照各個作業有不同的代碼。
- Status: 0=連線正常，其餘錯誤。
- FMH: 固定為 "00"。
- PTION: 固定為 "00"。
- devicecode: 固定為 "A1"。
- TxnStatus: 狀態代碼，0=交易處理成功，其他為失敗。
- Filler: 長度 22 位，可指定為任意數字。
- Date: 執行日期。
- Time: 執行時間。
- ExeBrkCod: 執行者代號，等於接收訊息時的 ExeBrkCod。
- TxnSeqNo: 交易序號，使用 ddHHmmss + "0"。
- TxCod: 交易代號，等於接收訊息時的 TxCod。
- StkCod: 固定為 "000001"。
- OpMsg: 長度 20 位，固定為 "Success"。

### 訊息回覆-失敗

API To User。
使用 SOAP HEADER。
應用於: User 送出 download / upload soap 後，API 檢測錯誤生成的 xml 內容。
其中差異為 : download 需將回覆內容產生 xml 檔案並上傳; upload 則直接作為 API 回覆訊息。

```xml
<BlueStar MsgName="{作業代碼}"
          xmlns="http://www.cedar.com.tw/bluestar/"
          RqUid="{UUID}"
          Status="{Status}">
    <FMH>XX</FMH>
    <PTION>XX</PTION>
    <devicecode>XX</devicecode>
    <TxnStatus>x</TxnStatus>
    <Filler>XXXXXX</Filler>
    <Date>yymmdd</Date>
    <Time>hhmmss</Time>
    <ERRORMSG>XXXXX</ERRORMSG>
</BlueStar>
```

欄位說明:

- Status: 0=連線正常，其餘錯誤。
- FMH: 使用預設 "XX"。
- PTION: 使用預設 "XX"。
- devicecode: 使用預設 "XX"。
- TxnStatus: 使用預設 "1"。
- Filler: 使用預設 22 位 "X"。
- Date: 處理日期。
- Time: 處理時間。
- ERRORMSG: 錯誤訊息，長度 40 位。

### 訊息回覆-檢核失敗

API To User。
使用 SOAP HEADER。
應用於: User 送出 download soap 後，API 檢測錯誤生成的 xml 內容。
其中差異為 : download 需將回覆內容產生 xml 檔案並上傳; upload 則直接作為 API 回覆訊息。

```xml
<BlueStar MsgName="{作業代碼}"
          xmlns="http://www.cedar.com.tw/bluestar/"
          RqUid="{UUID}"
          Status="{Status}">
    <Serverity>Error</Serverity>
    <StatusCode>XXXXX</StatusCode>
    <StatusDesc>XXXXXXXXXXXXXXXXXXX</StatusDesc>
</BlueStar>
```

欄位說明:

- Status: 0=連線正常，其餘錯誤。
- Serverity: 固定為 "Error"。
- StatusCode: 狀態代碼，隨機數字，長度 5。
- StatusDesc: 訊息描述。長度 100。

## 訊息欄位 XML 一覽表

| 中文名稱           | XML 命名         | 備註                      |
| :----------------- | :--------------- | :------------------------ |
| 帳號               | AccountNo        | 證商代號+帳號流水號 11 位 |
| 匯出帳號           | OutAccountNo     | 證商代號+帳號流水號 11 位 |
| 匯入帳號           | InAccountNo      | 證商代號+帳號流水號 11 位 |
| 連線證商代號       | BrkCod           | 連線公司代號，總公司代號  |
| 操作證商代號       | ExeBrkCod        | 操作公司代號              |
| 證券代號           | StockNo          |                           |
| 類別               | Type             |                           |
| 授信機構別         | BankingNo        |                           |
| 授信機構帳號       | BankingAccountNo |                           |
| 是/否              | YesNo            |                           |
| 數額               | StkShr           |                           |
| 戶名               | Name             |                           |
| 身份證字號         | IdNo             |                           |
| 重號序號           | RepNo            |                           |
| 營利事業統一編號   | BusNo            |                           |
| 戶別               | ActType          |                           |
| 出生日期           | Birthday         |                           |
| 電話號碼           | TelNo            |                           |
| 戶籍地址           | RegAddr          |                           |
| 通訊地址           | MailAddr         |                           |
| 法定代理人         | Agent            |                           |
| 證金代號           | BankCod          |                           |
| 郵遞區號           | Zone             |                           |
| 查詢密碼           | InqPwd           |                           |
| 款項帳號           | BankActNo        |                           |
| 交易序號           | TxnSeqNo         |                           |
| 變更項目代號       | ChangeItem       |                           |
| 申請方式           | ApplyKind        |                           |
| 費率               | Rates            |                           |
| 變更後資料         | ChangeData       |                           |
| 作業類別           | OperType         |                           |
| 投信投顧代號       | CINo             |                           |
| 電子郵件信箱       | eMail            |                           |
| 行動電話           | MobilePhone      |                           |
| 非集保戶帳號       | ActNo            |                           |
| 交易代號           | TxCod            |                           |
| 期貨交易人帳號     | FuturesAct       |                           |
| 查詢交易之識別碼   | RqUid            |                           |
| 證商代號           | BrokerNo         |                           |
| 交易類別           | TxnType          |                           |
| 餘額類型           | BalanceType      |                           |
| 確認狀況           | ConfirmStatus    |                           |
| 原因               | Reason           |                           |
| 交易日期           | MatchDate        |                           |
| 交割日期           | RemittanceDate   |                           |
| 成交日期           | TransactionDate  |                           |
| 原交易日期         | OriginalDate     |                           |
| 單據編號           | RecordNo         |                           |
| 保管機構代號       | CustodianNo      |                           |
| 傳送資料參加人代號 | SenderNo         |                           |
| 清除資料參加人代號 | CleanSenderNo    |                           |
| 帳號流水號         | ActSerNo         | 帳號流水號 7 位           |
| 管理者編號         | ManagerNo        |                           |
