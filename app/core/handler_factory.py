from typing import Dict, Type
from app.handlers.base_handler import BaseHandler
from app.handlers.fpc162_handler import FPC162Handler
from app.handlers.fpc165_handler import FPC165Handler
from app.handlers.fpc167_handler import FPC167Handler
from app.handlers.fpc180_handler import FPC180Handler
from loguru import logger


class HandlerFactory:
    _handlers: Dict[str, Type[BaseHandler]] = {
        "162F_FTP": FPC162Handler,
        "165F_FTP": FPC165Handler,
        "167F_FTP": FPC167Handler,
        "180F_FTP": FPC180Handler,
    }
    
    @classmethod
    def get_handler(cls, autoftpfun: str) -> BaseHandler:
        """根據業務訊息代碼取得對應的處理器"""
        handler_class = cls._handlers.get(autoftpfun)
        
        if not handler_class:
            logger.error(f"不支援的業務訊息代碼: {autoftpfun}")
            raise ValueError(f"不支援的業務訊息代碼: {autoftpfun}")
        
        return handler_class()
    
    @classmethod
    def register_handler(cls, autoftpfun: str, handler_class: Type[BaseHandler]):
        """註冊新的處理器"""
        cls._handlers[autoftpfun] = handler_class
        logger.info(f"註冊處理器: {autoftpfun} -> {handler_class.__name__}")
    
    @classmethod
    def get_supported_functions(cls) -> list:
        """取得所有支援的業務訊息代碼"""
        return list(cls._handlers.keys())