"""Query the separate matched-ARM64 project through Ghidra MCP."""
import asyncio
import json
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

OUT = Path(__file__).resolve().parent / 'native'

async def main():
    server = StdioServerParameters(command=sys.executable, args=['-c',
        'from ghidra_mcp.cli import main; main()', '--ghidra-server', 'http://127.0.0.1:8082/', '--timeout', '90'])
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            info = await session.call_tool('get_program_info', {})
            (OUT / 'mcp_program_info.json').write_text(info.model_dump_json(indent=2))
            assert 'AARCH64:LE:64:v8A' in info.model_dump_json()
            mapping = json.loads((OUT / 'mapping.json').read_text())
            assert mapping['derived_image_sha256'] in info.model_dump_json()
            for address in sys.argv[1:]:
                result = await session.call_tool('decompile_function_by_address', {'address': address})
                (OUT / ('mcp_decompile_' + address + '.json')).write_text(result.model_dump_json(indent=2))
                print(address, 'error=' + str(result.isError), flush=True)

if __name__ == '__main__':
    asyncio.run(main())
