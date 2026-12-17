import asyncio
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from copy import deepcopy
from types import SimpleNamespace
from unittest.mock import patch, AsyncMock

from automation_server_client import AutomationServer, WorkItemStatus
from q_digitalpost.models import DigitalPostResult, DeliveryMethod
import digitalpost_service as service
from outlook_service import hent_bilag


async def main():
    ats = AutomationServer.from_environment()
    workqueue = ats.workqueue()
    reference = os.getenv("DEBUG_ITEM_REFERENCE", "").strip()
    if not reference:
        raise ValueError("Udfyld DEBUG_ITEM_REFERENCE i .env.")
    items = workqueue.get_item_by_reference(
        reference=reference, status=WorkItemStatus.NEW,
    )
    if len(items) != 1:
        raise RuntimeError("Der skal findes præcis ét NEW-item.")

    # Arbejd kun på en lokal kopi. Ingen ATS-opdateringer.
    item = SimpleNamespace(id=items[0].id, data=deepcopy(items[0].data))
    existing = await asyncio.to_thread(service.find_forsendelse, item)
    print("Eksisterende reel Digital Post-bestilling:", bool(existing))
    if existing or item.data["box"].get("bestilling_startet"):
        print("Stop: Item har allerede en bestilling eller et uafklaret forsøg.")
        return

    folder_path = None
    try:
        with TemporaryDirectory(prefix="udk-digitalpost-test-") as folder:
            folder_path = Path(folder)
            files = await hent_bilag(item, folder)
            if not files:
                raise ValueError("Ingen PDF-bilag.")
            hovedbrev = await asyncio.to_thread(service.hent_hovedbrev)
            expected_files = {f["name"]: f["path"].read_bytes() for f in files}
            test_id = "TEST-IKKE-AFSENDT"

            async def simulated_send(**kwargs):
                # Brug repositoryets rene validering, ikke afsendelsesfunktionen.
                validated = service.DigitalPost._validate_request(
                    **kwargs, address=None,
                )
                assert kwargs["pdf_content"] == hovedbrev
                assert kwargs["file_name"] == "Hovedbrev.pdf"
                assert kwargs["cpr_or_cvr"] == "33236239"
                assert kwargs["subject"] == "Bedes videresendes til Udbetaling Danmark"
                assert kwargs["source_process"] == "forsendelse-af-dokumenter-til-udk"
                assert kwargs["source_item_id"] == item.id
                assert kwargs["delivery_method"] == DeliveryMethod.ONLY_DIGITAL_POST
                assert {a.file_name: a.content for a in kwargs["attachments"]} == expected_files
                print("OK: Hovedbrev.pdf bruges som hoveddokument")
                print(f"OK: {len(files)} PDF-bilag med korrekt indhold")
                print("OK: CVR 33236239 og korrekt emne")
                print("OK: Digital Post-validering gennemført")
                return DigitalPostResult(
                    forsendelses_id=test_id, queue_id=13,
                    document_count=len(files) + 1, status="QUEUED",
                )

            # Erstat alle skrivende kald, inden den rigtige service køres.
            with patch.object(service.DigitalPost, "send_digital_post", new_callable=AsyncMock, side_effect=simulated_send) as send, \
                 patch.object(service, "update_item_data") as update, \
                 patch.object(service, "find_forsendelse", return_value=None) as lookup, \
                 patch.object(service, "hent_hovedbrev", return_value=hovedbrev):
                assert await service.bestil_digital_post(item, files)
                assert item.data["box"]["forsendelses_id"] == test_id
                assert send.await_count == 1
                assert update.call_count == 1
                print("OK: Simuleret forsendelses-ID gemt i lokal box")

                # Simulér at køopslaget finder den tidligere bestilling.
                lookup.return_value = {"data": {"box": {"forsendelses_id": test_id}}}
                assert await service.bestil_digital_post(item, files)
                assert send.await_count == 1
                print("OK: Genkørsel genbruger bestilling uden nyt afsendelseskald")

                # Simulér et uafklaret forsøg uden fund i køen.
                lookup.return_value = None
                item.data["box"]["bestilling_startet"] = True
                try:
                    await service.bestil_digital_post(item, files)
                except RuntimeError as error:
                    if "Tidligere bestilling uafklaret" not in str(error):
                        raise
                else:
                    raise AssertionError("Uafklaret bestilling blev ikke blokeret")
                assert send.await_count == 1
                print("OK: Uafklaret bestilling blokeres")
    finally:
        if folder_path is not None:
            print("Midlertidige bilag slettet:", not folder_path.exists())
    print("Test gennemført. Ingen Digital Post bestilt eller sendt.")
    print("Ingen ATS-data, states eller status ændret.")


if __name__ == "__main__":
    asyncio.run(main())
