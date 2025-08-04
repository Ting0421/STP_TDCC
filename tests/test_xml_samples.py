"""測試用的XML範例"""

FPC162_SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<BlueStar MsgName="Auto_FTP" 
          xmlns="http://www.cedar.com.tw/bluestar/" 
          RqUid="12345678-1234-1234-1234-123456789012" 
          App="XML">
    <autoftpfun>162F_FTP</autoftpfun>
    <TxCod>162</TxCod>
    <BrkCod>1234</BrkCod>
    <BrokerNoLen>04</BrokerNoLen>
    <BrokerNo>1234</BrokerNo>
    <MarketTypeLen>01</MarketTypeLen>
    <MarketType>0</MarketType>
    <FileNo>000001</FileNo>
</BlueStar>"""

FPC165_SAMPLE = """<?xml version="1.0" encoding="UTF-8"?>
<BlueStar MsgName="Auto_FTP" 
          xmlns="http://www.cedar.com.tw/bluestar/" 
          RqUid="12345678-1234-1234-1234-123456789012" 
          App="XML">
    <autoftpfun>165F_FTP</autoftpfun>
    <TxCod>165</TxCod>
    <BrkCod>1234</BrkCod>
    <BrokerNoLen>04</BrokerNoLen>
    <BrokerNo>1234</BrokerNo>
    <StockNoLen>06</StockNoLen>
    <StockNo>999999</StockNo>
    <Option1Len>01</Option1Len>
    <Option1>1</Option1>
    <Option2Len>01</Option2Len>
    <Option2>0</Option2>
    <FileNo>000001</FileNo>
</BlueStar>"""