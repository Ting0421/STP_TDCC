# B00-傳送資料清檔

User To API。

```xml
<BlueStar MsgName="B00"
          xmlns="http://www.cedar.com.tw/bluestar/"
          RqUid="{UUID}">
    <TxCod>交易代號</TxCod> #交易代號，此交易為 B00
    <BrkCod>連線參加人代號</BrkCod> #連線參加人代號(總公司)
    <ExeBrkCod>操作參加人代號</ExeBrkCod> #操作參加人代號
    <SenderNoLen>04</SenderNoLen> #以 16 進制表示
    <SenderNo>證券商代號</SenderNo>
    <CleanSenderNoLen>04</CleanSenderNoLen> #以 16 進制表示
    <CleanSenderNo>清除保管機構代號</CleanSenderNo> #非必輸入
    <ActSerNoLen>07</ActSerNoLen> #以 16 進制表示
    <ActSerNo>清除交易帳號</ActSerNo> #非必輸入
    <RecordNoLen>07</RecordNoLen> #以 16 進制表示
    <RecordNo>清除交易編號</RecordNo> #非必輸入
    <RemittanceDateLen>07</RemittanceDateLen> #以 16 進制表示
    <RemittanceDate>資料日期</RemittanceDate> #清除資料日期(YYYMMDD)
    <OperTypeLen>01</OperTypeLen> #以 16 進制表示
    <OperType>清除檔案</OperType> #<1>交割資料 <2>信用附檔資料
</BlueStar>
```

說明:

所有欄位只進行讀取，只對以下欄位進行驗證:

- OperType:
  1=交割資料
  2=信用附檔資料
