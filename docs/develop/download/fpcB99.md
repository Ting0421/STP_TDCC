# B99-保管帳戶買進撥轉收檔

User To API。

```xml
<BlueStar MsgName=" Auto_FTP"
    xmlns="http://www.cedar.com.tw/bluestar/"
    RqUid="通用唯一識別碼"
    App="XML">
    <autoftpfun>B99F_FTP</autoftpfun> # 業務訊息代碼
    <TxCod>交易代號</TxCod> # 交易代號，此交易為 B99
    <BrkCod>參加人代號</BrkCod> # 發送者參加人代號
    <CustodianNoLen>04</CustodianNoLen> # 以 16 進制表示
    <CustodianNo>保管機構代號</CustodianNo> # 長度 4 位，保管機構
    <BrokerNoLen>02~04</BrokerNoLen> # 以 16 進制表示
    <BrokerNo>證商代號</BrokerNo> # 長度 04:查詢單家證券商資料。長度 03 或 02 碼:查詢總分公司資料。
    <StockNoLen>06</StockNoLen> # 以 16 進制表示
    <StockNo>證券代號</StockNo> # 證券代號
    <Option1Len>01</Option1Len> # 以 16 進制表示
    <Option1>查詢類別</Option1> # 1.保管機構查詢;2.證券商查詢
    <FileNo>XXXXXX</FileNo> # 長度 6 位，若不使用，忽略此一標記
</BlueStar>
```

說明:

所有欄位只進行讀取，只對以下欄位進行驗證:

- Option1:
  1 = 保管機構查詢
  2 = 證券商查詢
