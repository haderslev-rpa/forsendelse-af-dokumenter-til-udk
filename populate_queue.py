import asyncio

from q_haderslev_vbo.automation_server.ats_is_item_in_queue import (
    is_item_in_queue,
)

from q_haderslev_vbo.automation_server.ats_update_item_data import (
    update_item_data,
)

from outlook_service import hent_indbakke


async def populate_queue(workqueue, debug=False):

    for mail in await asyncio.to_thread(hent_indbakke):

        # Læsbart modtagelsestidspunkt i dansk tid
        modtaget = mail["received_datetime_danish"]

        # Brødtekst fra mailen
        broedtekst = mail["body_text"].strip()

        # Fjern linjeskift fra referencen
        broedtekst = " ".join(broedtekst.split())

        # Opret læsbar reference
        reference = f"{modtaget} - {broedtekst}"

        # Kontrollér om item allerede findes i køen
        if is_item_in_queue(
            queue_id=workqueue.id,
            item_reference=reference,
        ):
            continue

        data = {}

        update_item_data(
            data,
            box_updates={
                "message_id": mail["message_id"],
                "internet_message_id": mail.get(
                    "internet_message_id"
                ),
                "modtaget": modtaget,
            },
            update=False,
        )

        workqueue.add_item(
            data=data,
            reference=reference,
        )
