import asyncio
import logging

from datetime import datetime
from zoneinfo import ZoneInfo

from q_digitalpost.digital_post import DigitalPost

from q_digitalpost.models import (
    DeliveryMethod,
    DigitalPostAttachment,
)

from q_haderslev_vbo.automation_server.ats_find_items_by_box import (
    get_one_workitem_by_box_value,
)

from q_haderslev_vbo.automation_server.ats_update_item_data import (
    update_item_data,
)

from sharepoint_service import hent_hovedbrev

from configuration import (
    PROCESS_NAME,
    UDK_CVR,
    SUBJECT,
    MAIN_DOCUMENT,
    DIGITAL_POST_QUEUE_ID,
)

logger = logging.getLogger(__name__)


# ==========================================================
# START: find_forsendelse
# ==========================================================

def find_forsendelse(item):

    row = get_one_workitem_by_box_value(
        queue_id=DIGITAL_POST_QUEUE_ID,
        box_path="source_item_id",
        value=str(item.id),
    )

    if row:

        digitalpost_box = row["data"]["box"]

        if digitalpost_box.get("source_process") != PROCESS_NAME:

            raise RuntimeError(
                "Digital Post reference tilhører anden proces."
            )

    return row

# ==========================================================
# SLUT: find_forsendelse
# ==========================================================


# ==========================================================
# START: bestil_digital_post
# ==========================================================

async def bestil_digital_post(item, files) -> bool:

    """
    Bestiller Digital Post til Udbetaling Danmark.

    Returnerer True, når dokumenterne er uploadet til
    SharePoint, og Digital Post-itemet er oprettet.

    Afventer ikke den faktiske levering.
    """

    box = item.data["box"]

    # ------------------------------------------------------
    # Kontrollér eksisterende bestilling.
    # ------------------------------------------------------

    existing = await asyncio.to_thread(
        find_forsendelse,
        item,
    )

    if existing:

        existing_box = existing["data"]["box"]

        forsendelses_id = existing_box.get(
            "forsendelses_id"
        )

        if not forsendelses_id:

            raise RuntimeError(
                "Eksisterende Digital Post-bestilling "
                "mangler forsendelses-ID."
            )

        if (
            box.get("forsendelses_id")
            and box["forsendelses_id"] != forsendelses_id
        ):

            raise RuntimeError(
                "Digital Post-forsendelses-ID matcher ikke."
            )

        if existing.get("status") == "FAILED":

            raise RuntimeError(
                "Eksisterende Digital Post-bestilling er fejlet. "
                "Den må ikke genbestilles automatisk."
            )

        box["forsendelses_id"] = forsendelses_id

        box["digital_post_kvittering"] = {
            "forsendelses_id": forsendelses_id,
            "status": "QUEUED",
        }

        box["bestilling_startet"] = False

        update_item_data(
            item.data,
            item=item,
        )

        logger.info(
            "Eksisterende Digital Post-bestilling genbruges."
        )

        return True

    # ------------------------------------------------------
    # Beskyt mod dobbeltbestilling.
    # ------------------------------------------------------

    if box.get("forsendelses_id"):

        raise RuntimeError(
            "Der findes allerede et forsendelses-ID, "
            "men bestillingen kunne ikke findes i køen."
        )

    if box.get("bestilling_startet"):

        raise RuntimeError(
            "Tidligere bestilling uafklaret. "
            "Kontrollér Digital Post-køen før genkørsel."
        )

    # ------------------------------------------------------
    # Hent hovedbrev.
    # ------------------------------------------------------

    main = await asyncio.to_thread(
        hent_hovedbrev
    )

    # ------------------------------------------------------
    # Klargør bilag.
    # ------------------------------------------------------

    attachments = [
        DigitalPostAttachment(
            content=f["path"].read_bytes(),
            file_name=f["name"],
        )
        for f in files
    ]

    # ------------------------------------------------------
    # Registrér at bestillingen påbegyndes.
    # ------------------------------------------------------

    update_item_data(
        item.data,
        item=item,
        box_updates={
            "bestilling_startet": True,
        },
    )

    # ------------------------------------------------------
    # Bestil Digital Post.
    # ------------------------------------------------------

    result = await DigitalPost().send_digital_post(
        pdf_content=main,
        file_name=MAIN_DOCUMENT,
        cpr_or_cvr=UDK_CVR,
        subject=SUBJECT,

        # Sporbarhed til den oprindelige robot og ATS-item.
        source_process=PROCESS_NAME,
        source_item_id=item.id,

        delivery_method=DeliveryMethod.ONLY_DIGITAL_POST,
        attachments=attachments,
    )

    # ------------------------------------------------------
    # Kontrollér resultat.
    # ------------------------------------------------------

    if result.status == "NOT_SENT":

        update_item_data(
            item.data,
            item=item,
            box_updates={
                "bestilling_startet": False,
            },
        )

        return False

    if (
        result.status != "QUEUED"
        or not result.forsendelses_id
    ):

        raise RuntimeError(
            "Digital Post-bestillingen kunne ikke bekræftes."
        )

    # ------------------------------------------------------
    # Gem bekræftet bestilling.
    #
    # QUEUED betyder, at SharePoint-upload og oprettelsen
    # af Digital Post-itemet er gennemført.
    # ------------------------------------------------------

    bestaettings_tidspunkt = datetime.now(
        ZoneInfo("Europe/Copenhagen")
    ).isoformat()

    update_item_data(
        item.data,
        item=item,
        box_updates={
            "forsendelses_id": result.forsendelses_id,

            "bestilling_startet": False,

            "digital_post_kvittering": {
                "forsendelses_id": result.forsendelses_id,
                "status": "QUEUED",
                "bestilt_at": bestaettings_tidspunkt,
            },
        },
    )

    logger.info(
        "Digital Post bestilt. Forsendelses-ID: %s.",
        result.forsendelses_id,
    )

    return True

# ==========================================================
# SLUT: bestil_digital_post
# ==========================================================