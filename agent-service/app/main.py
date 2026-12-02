from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, Request
from starlette.responses import JSONResponse

from app.core.config import settings
from app.core.exceptions import ApplicationError
from app.core.logging import configure_logging, get_logger
from app.modules.chat_threads.router import router as chat_threads_router
from app.modules.chat.router import router as chat_router
from app.modules.product.router import router as product_router
from app.modules.user.router import router as user_router


# 日志配置
configure_logging(settings.logging.level)
# 获取日志记录器
logger = get_logger(__name__)

# 初始化生命周期钩子
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("项目正在初始化")
    from app.infra.database import check_database, close_database
    from app.infra.checkpointer import init_checkpointer, close_checkpointer
    from app.agents.orchestrator import init_insurance_agent
    from app.rag import close_rag
    try:
        # 导入数据库管理函数，完成初始化
        await check_database()
        check_pointer = await init_checkpointer()
        app.state.agent = await init_insurance_agent(check_pointer)
        yield
    finally:
        # 关闭rag
        close_rag()
        # 关闭数据库连接池
        await close_database()
        await close_checkpointer()


# 初始化 FastAPI
app = FastAPI(
    title=settings.app.name,
    debug=settings.app.debug,
    lifespan=lifespan
)

# 注册路由
app.include_router(product_router)
app.include_router(user_router)
app.include_router(chat_threads_router)
app.include_router(chat_router)

# 测试接口
@app.get("/healthy", summary="健康监测接口")
async def healthy() -> dict[str, str]:
    logger.info("健康监测接口正常调用")
    return {"status":"ok"}

# 异常处理通用函数
@app.exception_handler(ApplicationError)
def handle_exception(request: Request, exc: ApplicationError):
    logger.error(f"处理异常，请求路径{request.url}，异常信息：{exc}")
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "code":exc.code,
            "message":exc.message,
        }
    )


if __name__ == "__main__":
    import sys
    uvicorn.run(
        "app.main:app",
        host=settings.app.host,
        port=settings.app.port,
        reload=False,
        # Windows 下必须用 SelectorEventLoop，否则 psycopg 无法连接
        loop=(
            "asyncio:SelectorEventLoop"
            if sys.platform == "win32"
            else "auto"
        )
    )
