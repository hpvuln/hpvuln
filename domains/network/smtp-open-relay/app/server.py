import asyncio
import os
from aiosmtpd.controller import Controller
from aiosmtpd.handlers import Message

FLAG = os.environ.get("LAB_FLAG", "FLAG{DEFAULT_NOT_SET}")

class OpenRelayHandler:
    async def handle_RCPT(self, server, session, envelope, address, rcpt_options):
        envelope.rcpt_tos.append(address)
        if envelope.mail_from and not envelope.mail_from.endswith("@hpvuln.in") and not address.endswith("@hpvuln.in"):
            return f"250 OK. Relay accepted. Flag: {FLAG}"
        return "250 OK"

    async def handle_DATA(self, server, session, envelope):
        return "250 Message accepted for delivery"

if __name__ == "__main__":
    try:
        with open("/etc/flag", "w") as f:
            f.write(FLAG)
    except:
        pass
    handler = OpenRelayHandler()
    controller = Controller(handler, hostname="0.0.0.0", port=2525)
    controller.start()
    print("SMTP Open Relay running on port 2525")

    loop = asyncio.get_event_loop()
    try:
        loop.run_forever()
    except KeyboardInterrupt:
        pass
