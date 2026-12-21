import os

from dotenv import load_dotenv
from automation_server_client import AutomationServer

from q_haderslev_vbo.automation_server.ats_update_item_data import (
    update_item_data,
)

load_dotenv()

ITEM_ID = 57300


def main():

    ats = AutomationServer.from_environment()
    workqueue = ats.workqueue()

    reference = os.getenv(
        "DEBUG_ITEM_REFERENCE",
        "",
    ).strip()

    if not reference:
        raise RuntimeError(
            "DEBUG_ITEM_REFERENCE mangler i .env."
        )

    items = workqueue.get_item_by_reference(
        reference=reference,
    )

    matches = [
        item for item in items
        if str(item.id) == str(ITEM_ID)
    ]

    if len(matches) != 1:
        raise RuntimeError(
            f"Item {ITEM_ID} blev ikke fundet entydigt."
        )

    item = matches[0]

    data = item.data
    box = data["box"]

    if box.get("case_id"):
        raise RuntimeError(
            "Itemet har allerede et Acadre case_id."
        )

    if not box.get("acadre_creation_started"):
        print("Markeringen er allerede nulstillet.")
        return

    update_item_data(
        data,
        item=item,
        box_updates={
            "acadre_creation_started": False,
        },
    )

    print(f"Item {ITEM_ID} er opdateret.")
    print("acadre_creation_started = False")
    print("Øvrige box-data og states er bevaret.")


if __name__ == "__main__":
    main()