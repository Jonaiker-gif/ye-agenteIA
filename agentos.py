"""Compatibility entry point for the LangChain backend."""
import asyncio
import os
import sys
import selectors
import uvicorn
from backend.app import app

if __name__ == '__main__':
    config = uvicorn.Config('backend.app:app', host='127.0.0.1', port=int(os.getenv('PORT', '7777')))
    if sys.platform == 'win32':
        asyncio.run(uvicorn.Server(config).serve(), loop_factory=lambda: asyncio.SelectorEventLoop(selectors.SelectSelector()))
    else:
        asyncio.run(uvicorn.Server(config).serve())
