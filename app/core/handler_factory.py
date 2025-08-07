from typing import Dict, Type, Union

from loguru import logger

from app.handlers.base_handler import BaseHandler
from app.handlers.fpc165_handler import FPC165Handler
from app.handlers.fpc167_handler import FPC167Handler
from app.handlers.fpc180_handler import FPC180Handler
from app.handlers.fpc182_handler import FPC182Handler
from app.handlers.fpc185_handler import FPC185Handler
from app.handlers.fpc374_handler import FPC374Handler
from app.handlers.fpc781_handler import FPC781Handler
from app.handlers.fpc783_handler import FPC783Handler
from app.handlers.fpcB02_handler import FPCB02Handler
from app.handlers.fpcK17_handler import FPCK17Handler
from app.handlers.fpcB98_handler import FPCB98Handler
from app.handlers.fpcA68_handler import FPCA68Handler

# Upload功能處理器
from app.handlers.upload.base_upload_handler import BaseUploadHandler
from app.handlers.upload.stp140_handler import STP140Handler
from app.handlers.upload.stp146_handler import STP146Handler


class HandlerFactory:
    # 取得檔案功能處理器 (原有功能)
    _handlers: Dict[str, Type[BaseHandler]] = {
        "165F_FTP": FPC165Handler,
        "167F_FTP": FPC167Handler,
        "180F_FTP": FPC180Handler,
        "182F_FTP": FPC182Handler,
        "185F_FTP": FPC185Handler,
        "374F_FTP": FPC374Handler,
        "781F_FTP": FPC781Handler,
        "783F_FTP": FPC783Handler,
        "B02F_FTP": FPCB02Handler,
        "K17F_FTP": FPCK17Handler,
        "B98F_FTP": FPCB98Handler,
        "A68F_FTP": FPCA68Handler,
    }
    
    # 要求檔案功能處理器 (Upload功能)
    _upload_handlers: Dict[str, Type[BaseUploadHandler]] = {
        "140": STP140Handler,
        "146": STP146Handler,
    }

    @classmethod
    def get_handler(cls, function_code: str) -> Union[BaseHandler, BaseUploadHandler]:
        """根據功能代碼取得對應的處理器"""
        # 先檢查是否為Upload功能 (純數字格式)
        if function_code.isdigit():
            handler_class = cls._upload_handlers.get(function_code)
            if handler_class:
                logger.info(f"取得Upload處理器: {function_code}")
                return handler_class()
        
        # 檢查是否為取得檔案功能 (xxxF_FTP格式)
        handler_class = cls._handlers.get(function_code)
        if handler_class:
            logger.info(f"取得FPC處理器: {function_code}")
            return handler_class()

        logger.error(f"不支援的功能代碼: {function_code}")
        raise ValueError(f"不支援的功能代碼: {function_code}")

    @classmethod
    def register_handler(cls, function_code: str, handler_class: Type[BaseHandler]):
        """註冊新的取得檔案處理器"""
        cls._handlers[function_code] = handler_class
        logger.info(f"註冊取得檔案處理器: {function_code} -> {handler_class.__name__}")
    
    @classmethod
    def register_upload_handler(cls, function_code: str, handler_class: Type[BaseUploadHandler]):
        """註冊新的要求檔案處理器"""
        cls._upload_handlers[function_code] = handler_class
        logger.info(f"註冊要求檔案處理器: {function_code} -> {handler_class.__name__}")

    @classmethod
    def get_supported_functions(cls) -> dict:
        """取得所有支援的功能代碼"""
        return {
            "download_functions": list(cls._handlers.keys()),
            "upload_functions": list(cls._upload_handlers.keys()),
            "all_functions": list(cls._handlers.keys()) + list(cls._upload_handlers.keys())
        }
