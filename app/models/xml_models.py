from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from app.utils.timezone import get_current_time


class BlueStarHeader(BaseModel):
    msg_name: str = Field(default="Auto_FTP")
    xmlns: str = Field(default="http://www.cedar.com.tw/bluestar/")
    rq_uid: str = Field(description="通用唯一識別碼 (UUID)")
    app: str = Field(default="XML")


class BaseFPCRequest(BaseModel):
    header: BlueStarHeader
    autoftpfun: str = Field(description="業務訊息代碼")
    tx_cod: str = Field(description="交易代號")
    brk_cod: str = Field(description="參加人代號")
    broker_no_len: str = Field(description="證商代號長度(16進制)")
    broker_no: str = Field(description="證商代號")
    file_no: Optional[str] = Field(default=None, description="檔案編號")


class FPC162Request(BaseFPCRequest):
    market_type_len: str = Field(default="01", description="市場別長度")
    market_type: str = Field(description="市場別: 0-集中市場, 1-櫃檯市場")
    

class FPC165Request(BaseFPCRequest):
    stock_no_len: str = Field(default="06", description="證券代號長度(16進制)")
    stock_no: str = Field(default="999999", description="證券代號, 999999表全部")
    option1_len: str = Field(default="01", description="查詢類別長度(16進制)")
    option1: str = Field(default="1", description="查詢類別")
    option2_len: str = Field(default="01", description="證券類型長度(16進制)")
    option2: str = Field(default="1", description="證券類型")


class APIResponse(BaseModel):
    success: bool
    message: str
    data: Optional[Dict[Any, Any]] = None
    file_path: Optional[str] = None
    timestamp: str = Field(default_factory=lambda: get_current_time().isoformat())