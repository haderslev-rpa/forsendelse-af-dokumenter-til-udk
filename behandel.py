from outlook_service import (
    hent_bilag,
    slet_mail,
)

from cpr_service import (
    find_cpr,
    kontroller_cpr,
)

from digitalpost_service import (
    bestil_digital_post,
)

from acadre_service import (
    opret_acadre_sag,
    journaliser_dokumenter,
    afslut_acadre_sag,
)

from automation_server_client import WorkItemError

from configuration import LIVE

from q_haderslev_vbo.diverse.test_stop import test_stop


# ==========================================================
# BEHANDLING AF WORK ITEM
# ==========================================================

async def behandel_page(
    item,
    session,
    page,
    folder,
    test: bool = False,
):
    """
    Behandler ét work item fra UDK-køen.

    Processen gennemføres i fem stateområder.

    Allerede gennemførte stateområder springes over.

    Digital Post afventes ikke efter bekræftet bestilling.
    """

    from q_haderslev_vbo.automation_server.ats_update_item_data import (
        update_item_data,
    )

    from q_haderslev_vbo.automation_server.ats_find_state import (
        find_state,
    )

    import logging

    logger = logging.getLogger(__name__)

    data = item.data

    # ==========================================================
    # STATES
    # ==========================================================

    class States:

        BESTIL_DIGITAL_POST = (
            "1.0 Digital Post bestilt"
        )

        OPRET_ACADRE_SAG = (
            "2.0 Acadre sag oprettet"
        )

        JOURNALISER_DOKUMENTER = (
            "3.0 Dokumenter journaliseret"
        )

        AFSLUT_ACADRE_SAG = (
            "4.0 Acadre sag afsluttet"
        )

        SLET_MAIL = (
            "5.0 Mail slettet"
        )

    # ==========================================================
    # HELPERS
    # ==========================================================

    def mangler_state(state, step):

        states = data.get("state", [])

        match = next(
            (
                s for s in states
                if state in s
            ),
            None,
        )

        if match:

            log_step(
                step,
                f'Skip "{match}"',
            )

            return False

        return True

    def set_state(state):

        update_item_data(
            data,
            item=item,
            state=state,
        )

    def log_step(step, text):

        logger.info(
            f"[{step}] {text}"
        )

    # ==========================================================
    # PRODUKTIONSKONTROL
    # ==========================================================

    if not LIVE:

        raise WorkItemError(
            "LIVE=False. Ingen produktionshandlinger tilladt."
        )

    box = data["box"]

    files = []

    # ==========================================================
    # KLARGØRING
    # ==========================================================
    #
    # CPR og bilag er klargøring og ikke permanente states.
    #
    # Bilag hentes kun, hvis de stadig skal bruges til
    # Digital Post eller journalisering.
    # ==========================================================

    if (
        mangler_state(
            States.BESTIL_DIGITAL_POST,
            "BESTIL_DIGITAL_POST",
        )
        or mangler_state(
            States.JOURNALISER_DOKUMENTER,
            "JOURNALISER_DOKUMENTER",
        )
    ):

        # ------------------------------------------------------
        # FIND OG KONTROLLÉR CPR
        # ------------------------------------------------------

        if not box.get("cpr"):

            if not await find_cpr(item):

                raise WorkItemError(
                    "Manuel 1: CPR ikke entydigt"
                )

            if not await kontroller_cpr(item):

                raise WorkItemError(
                    "Manuel 1: CPR findes ikke"
                )

        else:

            if not await kontroller_cpr(item):

                raise WorkItemError(
                    "Manuel 1: CPR findes ikke"
                )

        # ------------------------------------------------------
        # HENT PDF-BILAG
        # ------------------------------------------------------

        files = await hent_bilag(
            item,
            folder,
        )

        if not files:

            raise WorkItemError(
                "Manuel 2: Ingen PDF-bilag"
            )

        # ------------------------------------------------------
        # KONTROLLÉR AT BILAG IKKE ER ÆNDRET
        # ------------------------------------------------------

        manifest = [
            {
                k: f[k]
                for k in (
                    "id",
                    "name",
                    "sha256",
                )
            }
            for f in files
        ]

        if (
            box.get("bilag")
            and box["bilag"] != manifest
        ):

            raise WorkItemError(
                "Bilag ændret siden første behandling"
            )

        update_item_data(
            data,
            item=item,
            box_updates={
                "bilag": manifest,
            },
        )

    # ==========================================================
    step = "BESTIL_DIGITAL_POST"
    # ==========================================================
    state = getattr(States, step)

    if mangler_state(state, step):

        log_step(step, "Start")

        # Bestillingen er gennemført, når dokumenterne
        # er uploadet til SharePoint, og itemet er
        # oprettet i Digital Post-køen.
        #
        # Den faktiske levering afventes ikke.

        if await bestil_digital_post(
            item,
            files,
        ):

            set_state(state)

        else:

            raise WorkItemError(
                "Digital Post ikke bestilt"
            )

    # ==========================================================
    step = "OPRET_ACADRE_SAG"
    # ==========================================================
    state = getattr(States, step)

    if mangler_state(state, step):

        log_step(step, "Start")

        if await opret_acadre_sag(
            item,
            session,
            page,
        ):

            set_state(state)

        else:

            raise WorkItemError(
                "Manuel 3: Acadre-sag ikke oprettet"
            )

    # ==========================================================
    step = "JOURNALISER_DOKUMENTER"
    # ==========================================================
    state = getattr(States, step)

    if mangler_state(state, step):

        log_step(step, "Start")

        if await journaliser_dokumenter(
            item,
            session,
            page,
            files,
        ):

            set_state(state)

        else:

            raise WorkItemError(
                "Journalisering ikke gennemført"
            )

    # ==========================================================
    step = "AFSLUT_ACADRE_SAG"
    # ==========================================================
    state = getattr(States, step)

    if mangler_state(state, step):

        log_step(step, "Start")

        if await afslut_acadre_sag(
            item,
            session,
            page,
        ):

            set_state(state)

        else:

            raise WorkItemError(
                "Sag ikke afsluttet"
            )

    # ==========================================================
    step = "SLET_MAIL"
    # ==========================================================
    state = getattr(States, step)

    if mangler_state(state, step):

        log_step(step, "Start")

        if await slet_mail(item):

            set_state(state)

        else:

            raise WorkItemError(
                "Mail ikke flyttet"
            )

    # ==========================================================
    # AFSLUT BEHANDLING
    # ==========================================================

    return not mangler_state(
        States.SLET_MAIL,
        "SLET_MAIL",
    )