# B01-證券商買賣交割資料媒體傳送

User To API。

```xml
<BlueStar MsgName="B01"
          xmlns="http://www.cedar.com.tw/bluestar/"
          RqUid="{UUID}">
    <TxCod>交易代號</TxCod> #交易代號，此交易為 B01
    <BrkCod>連線參加人代號</BrkCod> #連線參加人代號(總公司)
    <ExeBrkCod>操作參加人代號</ExeBrkCod> #操作參加人代號
    <RecCnt>0~6</RecCnt> #傳輸資料最大筆數 6，結束時為 0
    <VerNo>00/01</VerNo> #第一次傳輸時為 00，接續資料時為 01
    <InpFld>成交日期+證商代號</InpFld> #7+4 位，共 11 位
    <FileDat>參考 SMART-B01 交易文件</FileDat> #每筆紀錄長度為 280，結束時皆為 0，每筆記錄以 0D0A 換行
</BlueStar>
```

說明:

所有欄位只進行讀取，只對以下欄位進行驗證:

- None
