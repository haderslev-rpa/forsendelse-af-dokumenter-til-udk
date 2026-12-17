import asyncio
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from automation_server_client import AutomationServer, WorkItemStatus
from cpr_service import find_cpr, kontroller_cpr
from outlook_service import hent_bilag
from sharepoint_service import hent_hovedbrev


async def main():
    ats = AutomationServer.from_environment()
    workqueue = ats.workqueue()
    reference = os.getenv("DEBUG_ITEM_REFERENCE", "").strip()
    if not reference:
        raise ValueError("Udfyld DEBUG_ITEM_REFERENCE i .env.")

    items = workqueue.get_item_by_reference(
        reference=reference,
        status=WorkItemStatus.NEW,
    )
    if len(items) != 1:
        raise RuntimeError("Der skal findes præcis ét NEW-item.")

    item = items[0]
    # Ingen with item, statusændringer eller ATS-opdateringer i testen.
    print("1. Finder CPR i hele brødteksten")
    if not await find_cpr(item):
        raise ValueError("Intet entydigt CPR i brødteksten.")
    print("OK: Ét CPR fundet")

    print("2. Kontrollerer CPR i Datafordeler")
    if not await kontroller_cpr(item):
        raise ValueError("CPR findes ikke i Datafordeler.")
    print("OK: CPR findes")

    folder_path = None
    try:
        with TemporaryDirectory(prefix="udk-test-") as folder:
            folder_path = Path(folder)
            print("3. Henter PDF-bilag fra Outlook")
            files = await hent_bilag(item, folder)
            if not files:
                raise ValueError("Ingen PDF-bilag.")
            print(f"OK: {len(files)} PDF-bilag hentet")

            print("4. Henter hovedbrev fra SharePoint")
            hovedbrev = await asyncio.to_thread(hent_hovedbrev)
            print(f"OK: Hovedbrev hentet ({len(hovedbrev)} bytes)")
    finally:
        if folder_path is not None:
            print(f"Midlertidige bilag slettet: {not folder_path.exists()}")

    print("Test gennemført. Ingen post sendt, ingen Acadresag oprettet,")
    print("ingen mail slettet og ingen ATS-states eller status ændret.")


if __name__ == "__main__":
    asyncio.run(main())
