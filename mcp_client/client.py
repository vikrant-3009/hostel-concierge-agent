import asyncio
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters


PROJECT_ROOT = Path(__file__).resolve().parent.parent


async def main():
  # Configure the MCP server subprocess
  server_params = StdioServerParameters(
      command=sys.executable,
      args=["-m", "mcp_server.server"],
      cwd=str(PROJECT_ROOT)
  )

  # Connect to the MCP server
  async with Client(server_params) as client:

    print("\nConnected to Sunrise Hostel MCP Server")

    # Discover available tools
    tools_result = await client.list_tools()

    print("\nAvailable MCP tools:")

    for tool in tools_result.tools:
      print(f"- {tool.name}: {tool.description}")

    # Test the read-only booking tool
    # print("\nTesting get_my_booking:")

    # result = await client.call_tool(
    #     "get_my_booking",
    #     {}
    # )

    # print(result)


if __name__ == "__main__":
  asyncio.run(main())
