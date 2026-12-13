import logging
import sys

from mcp.server.fastmcp import FastMCP

from database.db import init_db
from tools import assistant_tools, expiration_tools, inventory_tools, recipe_tools, shopping_tools

# With the stdio transport, stdout IS the protocol channel: a stray print() would corrupt it.
# So all logging goes to stderr (Claude Desktop writes it to mcp-server-smart-kitchen.log).
logging.basicConfig(stream=sys.stderr, level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("smart-kitchen")

mcp = FastMCP("smart-kitchen")
inventory_tools.register(mcp)
expiration_tools.register(mcp)
recipe_tools.register(mcp)
shopping_tools.register(mcp)
assistant_tools.register(mcp)

if __name__ == "__main__":
    init_db()
    log.info("Smart Kitchen MCP server starting (stdio)")
    mcp.run(transport="stdio")
