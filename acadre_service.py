from datetime import datetime
from zoneinfo import ZoneInfo

from q_acadre.functionality.launch import launch_acadre

from q_acadre.functionality.sager import (
    create_citizen_case_via_api,
    get_user_by_display_name,
    change_case_status,
)

from q_acadre.functionality.dokumenter import (
    upload_document_to_case,
)

from q_haderslev_vbo.automation_server.ats_update_item_data import (
    update_item_data,
)

from configuration import (
    LIVE,
    ACADRE_DOCUMENT_TITLE,
    ACADRE_DOCUMENT_CATEGORY,
    ACADRE_DOCUMENT_CASEWORKER,
    ACADRE_PUBLIC_ACCESS_VALUE,
    ACADRE_CASE_STATUS,
    ACADRE_CASE_CONTENT,
    ACADRE_CASE_SUBJECT_CODE,
    ACADRE_CASE_FACET_CODE,
    ACADRE_CASE_ACCESS_CODE,
    ACADRE_CASE_RETENTION_CODE,
    ACADRE_CASE_RESPONSIBLE_EMPLOYEE,
    ACADRE_CASE_RESPONSIBLE_UNIT_ID,
    ACADRE_CASE_RESPONSIBLE_UNIT_NAME,
    ACADRE_CASE_PUBLIC_ACCESS_VALUE,
    ACADRE_CASE_TIMEOUT_MS,
)


# ==========================================================
# START: opret_acadre_sag
# ==========================================================

async def opret_acadre_sag(item, session, page) -> bool:

    box = item.data["box"]

    # Genbrug allerede oprettet sag.
    if box.get("case_id"):
        return True

    if not ACADRE_CASE_PUBLIC_ACCESS_VALUE:
        raise RuntimeError(
            "Aktindsigtsværdi for borgersagen mangler."
        )

    if box.get("acadre_creation_started"):
        raise RuntimeError(
            "Tidligere sagsoprettelse er uafklaret. "
            "Kontrollér Acadre inden genkørsel."
        )

    await launch_acadre(
        page=page,
        session=session,
    )

    # Find teknisk ID på sagsansvarlig.

    user = await get_user_by_display_name(
        page=page,
        display_name=ACADRE_CASE_RESPONSIBLE_EMPLOYEE,
        timeout_ms=ACADRE_CASE_TIMEOUT_MS,
    )

    employee_id = user["id"]

    dags_dato = datetime.now(
        ZoneInfo("Europe/Copenhagen")
    ).strftime("%d-%m-%Y")

    # Registrér at en rigtig sagsoprettelse påbegyndes.
    # Forhindrer blind genkørsel ved et uafklaret API-svar.

    if LIVE:

        box["acadre_creation_started"] = True

        update_item_data(
            item.data,
            item=item,
        )

    result = await create_citizen_case_via_api(
        page=page,
        cpr=box["cpr"],
        case_content=ACADRE_CASE_CONTENT,
        case_date=dags_dato,
        subject_code=ACADRE_CASE_SUBJECT_CODE,
        facet_code=ACADRE_CASE_FACET_CODE,
        responsible_employee_id=employee_id,
        responsible_unit_id=ACADRE_CASE_RESPONSIBLE_UNIT_ID,
        public_access_value=ACADRE_CASE_PUBLIC_ACCESS_VALUE,
        retention_code=ACADRE_CASE_RETENTION_CODE,
        access_code=ACADRE_CASE_ACCESS_CODE,
        case_status=ACADRE_CASE_STATUS,
        responsible_employee_text=ACADRE_CASE_RESPONSIBLE_EMPLOYEE,
        responsible_unit_text=ACADRE_CASE_RESPONSIBLE_UNIT_NAME,
        facet_display_text="G01 - Generelle sager",
        timeout_ms=ACADRE_CASE_TIMEOUT_MS,
        dry_run=not LIVE,
    )

    if not result.get("success"):

        if LIVE and result.get("created") is False:
            box.pop("acadre_creation_started", None)
            update_item_data(item.data, item=item)

        raise RuntimeError(
            "Borgersagsoprettelsen kunne ikke gennemføres."
        )

    if not LIVE:

        print("DRY RUN: Borgersagen er kontrolleret.")
        print("Sagen er ikke gemt.")
        print(
            "Slettekode:",
            result.get("deletion_code"),
        )

        return False

    if (
        result.get("created") is not True
        or not result.get("case_id")
        or not result.get("case_url")
    ):
        raise RuntimeError(
            "Acadre har ikke bekræftet sagsoprettelsen."
        )

    box["case_id"] = result["case_id"]
    box["case_url"] = result["case_url"]

    box.pop("acadre_creation_started", None)

    update_item_data(
        item.data,
        item=item,
    )

    return True


# ==========================================================
# SLUT: opret_acadre_sag
# ==========================================================


# ==========================================================
# START: journaliser_dokumenter
# ==========================================================

async def journaliser_dokumenter(
    item,
    session,
    page,
    files,
) -> bool:

    box = item.data["box"]

    if not LIVE:
        return False

    if not box.get("case_id") or not ACADRE_PUBLIC_ACCESS_VALUE:
        raise RuntimeError(
            "Acadre case_id eller aktindsigtsværdi mangler."
        )

    await launch_acadre(
        page=page,
        session=session,
    )

    journal = box.setdefault(
        "journaliserede_bilag",
        {},
    )

    date = datetime.now(
        ZoneInfo("Europe/Copenhagen")
    ).strftime("%d-%m-%Y")

    for f in files:

        key = f["id"]

        if journal.get(key, {}).get("document_id"):
            continue

        if journal.get(key):
            raise RuntimeError(
                "Uafklaret dokumentimport; "
                "kontrollér Acadre før retry."
            )

        journal[key] = {
            "started": True,
        }

        update_item_data(
            item.data,
            item=item,
        )

        result = await upload_document_to_case(
            page=page,
            session=session,
            case_id=box["case_id"],
            file_path=f["path"],
            title=ACADRE_DOCUMENT_TITLE,
            document_type="U",
            category=ACADRE_DOCUMENT_CATEGORY,
            caseworker=ACADRE_DOCUMENT_CASEWORKER,
            content_description=f["name"],
            public_access=ACADRE_PUBLIC_ACCESS_VALUE,
            status="J",
            document_date=date,
            journal_date=date,
            access_code=ACADRE_CASE_ACCESS_CODE,
        )

        if (
            not result.get("document_id")
            or not result.get("document_url")
        ):
            raise RuntimeError(
                "Journalisering ikke bekræftet."
            )

        journal[key] = {
            "document_id": result["document_id"],
            "document_url": result["document_url"],
        }

        update_item_data(
            item.data,
            item=item,
        )

    return True


# ==========================================================
# SLUT: journaliser_dokumenter
# ==========================================================


# ==========================================================
# START: afslut_acadre_sag
# ==========================================================

async def afslut_acadre_sag(
    item,
    session,
    page,
) -> bool:

    if not LIVE:
        return False

    box = item.data["box"]

    await launch_acadre(
        page=page,
        session=session,
    )

    result = await change_case_status(
        page=page,
        case_id=box["case_id"],
        status="A",
    )

    return (
        result.get("success") is True
        and result.get("status") == "A"
    )


# ==========================================================
# SLUT: afslut_acadre_sag
# ==========================================================