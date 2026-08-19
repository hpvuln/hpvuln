import asyncio
import os

FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

async def handle_client(reader, writer):
    try:
        writer.write(b"Telnet Server v1.0\r\n")
        writer.write(b"Username: ")
        await writer.drain()
        username = await reader.readuntil(b'\n')

        writer.write(b"Password: ")
        await writer.drain()
        password = await reader.readuntil(b'\n')

        if username.strip() == b"admin" and password.strip() == b"admin123":
            writer.write(f"Authentication successful!\r\nFlag: {FLAG}\r\n".encode())
        else:
            writer.write(b"Invalid credentials.\r\n")

        await writer.drain()
    except Exception:
        pass
    finally:
        writer.close()

async def main():
    try:
        with open("/etc/flag", "w") as f:
            f.write(FLAG)
    except:
        pass
    server = await asyncio.start_server(handle_client, '0.0.0.0', 8023)
    async with server:
        await server.serve_forever()

if __name__ == '__main__':
    asyncio.run(main())
