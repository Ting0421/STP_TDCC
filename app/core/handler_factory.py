from typing import Dict, Type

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


class HandlerFactory:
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
