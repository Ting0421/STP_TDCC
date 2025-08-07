# A50-賣出數額控管解除

User To API。

```xml
<BlueStar MsgName="A50"
          xmlns="http://www.cedar.com.tw/bluestar/"
          RqUid="{UUID}">
    <TxCod>交易代號</TxCod> #交易代號，此交易為 A50
    <BrkCod>連線參加人代號</BrkCod> #連線參加人代號(總公司)
    <ExeBrkCod>操作參加人代號</ExeBrkCod> #操作參加人代號
    <AccountNoLen>0B</AccountNoLen> #以 16 進制表示
    <AccountNo>帳號</AccountNo> #帳號
    <StockNoLen>04~06</StockNoLen> #以 16 進制表示
    <StockNo>證券代號</StockNo> #證券代號
    <TypeLen>01</TypeLen> #以 16 進制表示
    <Type>解除類別</Type> #解除類別 <0>一般部位 <1>借券部位
    <StkShrLen>0D</StkShrLen> #以 16 進制表示
    <StkShr>數額</StkShr> #整數 13 位
</BlueStar>
```

說明:

所有欄位只進行讀取，只對以下欄位進行驗證:

- Type:
  0=一般部位
  1=借券部位
