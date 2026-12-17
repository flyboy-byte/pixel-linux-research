#!/usr/bin/env python3
"""Tiny HTTPS-only CONNECT proxy for lending the laptop's internet to the phone over ssh -R. No root.
Listens on 127.0.0.1 only, allows port 443 only, refuses private and loopback destinations."""
import asyncio, ipaddress, socket, sys

async def pipe(r, w):
    try:
        while data := await r.read(65536):
            w.write(data)
            await w.drain()
    except (ConnectionError, asyncio.CancelledError):
        pass
    finally:
        w.close()

async def handle(cr, cw):
    try:
        head = await asyncio.wait_for(cr.readuntil(b"\r\n\r\n"), 15)
        method, target = head.split(b" ", 2)[:2]
        host, _, port = target.decode().rpartition(":")
        if method != b"CONNECT" or port != "443":
            raise PermissionError
        infos = await asyncio.get_running_loop().getaddrinfo(host.strip("[]"), 443, type=socket.SOCK_STREAM)
        ips = [i[4][0] for i in infos if ipaddress.ip_address(i[4][0]).is_global]
        ur = uw = None
        for ip in ips:
            try:
                ur, uw = await asyncio.wait_for(asyncio.open_connection(ip, 443), 10)
                break
            except (OSError, asyncio.TimeoutError):
                continue
        if not uw:
            raise PermissionError
    except Exception:
        cw.write(b"HTTP/1.1 403 Forbidden\r\n\r\n")
        cw.close()
        return
    cw.write(b"HTTP/1.1 200 Connection established\r\n\r\n")
    await asyncio.gather(pipe(cr, uw), pipe(ur, cw))

async def main(port):
    server = await asyncio.start_server(handle, "127.0.0.1", port)
    async with server:
        await server.serve_forever()

asyncio.run(main(int(sys.argv[1])))
