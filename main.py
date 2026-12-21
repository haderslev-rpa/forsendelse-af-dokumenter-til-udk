import asyncio
import logging
import os
import re
import sys

from datetime import datetime, timedelta, timezone
from tempfile import TemporaryDirectory
from automation_server_client import AutomationServer, Credential, WorkItemError, WorkItemStatus, Workqueue
from q_haderslev_vbo.automation_server.ats_update_item_data import update_item_data
from q_haderslev_vbo.playwright.browser_session import BrowserSession
from configuration import ACADRE_CREDENTIAL_NAME, DEFER_MINUTES, LIVE
from populate_queue import populate_queue
from behandel import behandel_page


# ============================================================
# START: LOGGING
# ============================================================

class UDKLogFilter(logging.Filter):

    ALLOWED_MESSAGES = {
        "[BEKRAEFT_DIGITAL_POST] Start",
        "[OPRET_ACADRE_SAG] Start",
        "Søger efter borger i Acadre.",
        "Borgeren blev fundet entydigt i Acadre.",
        "Mailen er flyttet til Slettet post.",
    }

    ALLOWED_PATTERNS = (
        re.compile(
            r"^URL: https?://.+/Frontend/CM/Case/Details\?caseId=\d+$"
        ),
        re.compile(
            r"^Dokumentet blev oprettet med documentId \d+\.$"
        ),
        re.compile(
            r"^Sagsstatus ændret og verificeret\. "
            r"caseId=\d+, status=[ABPS]\.$"
        ),
    )

    STATUS_NAMES = {
        "A": "Afsluttet",
        "B": "Under behandling",
        "P": "Passiv",
        "S": "Periodeskiftet",
    }

    def filter(self, record: logging.LogRecord) -> bool:

        # Behold fejl og advarsler.
        if record.levelno >= logging.WARNING:
            return True

        message = record.getMessage().strip()

        if message in self.ALLOWED_MESSAGES:
            return True

        for pattern in self.ALLOWED_PATTERNS:

            if pattern.fullmatch(message):

                if message.startswith(
                    "Sagsstatus ændret og verificeret."
                ):
                    for code, name in self.STATUS_NAMES.items():

                        if message.endswith(f"status={code}."):

                            record.msg = message.replace(
                                f"status={code}.",
                                f"status={name}.",
                            )

                            record.args = ()
                            break

                return True

        return False


logging.basicConfig(
    level=logging.INFO,
    format=(
        "%(asctime)s [%(levelname)s] "
        "%(name)s: %(message)s"
    ),
    force=True,
)

logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("automation_server_client").setLevel(logging.WARNING)


# Global filtrering af Python-logbeskeder.
# Ved lokal debug bevares eksisterende logging.

if "--debug" not in sys.argv:

    udk_log_filter = UDKLogFilter()

    original_logger_handle = logging.Logger.handle

    def filtered_logger_handle(self, record):

        if udk_log_filter.filter(record):

            original_logger_handle(self, record)

    logging.Logger.handle = filtered_logger_handle

    for handler in logging.getLogger().handlers:

        handler.setFormatter(
            logging.Formatter("%(message)s")
        )


logger = logging.getLogger(__name__)

# ============================================================
# SLUT: LOGGING
# ============================================================


def _vaelg_items_til_behandling(workqueue: Workqueue):
    """
    Vælger items til behandling.

    Output:
    - Hvis DEBUG_ITEM_REFERENCE i .env mangler eller er tom:
      Returneres selve workqueue til normal behandling.

    - Hvis DEBUG_ITEM_REFERENCE har en værdi:
      Returneres en liste med kun det første fundne NEW-item.
      Itemet ændres til status "in progress".
    """

    item_reference = os.getenv(
        "DEBUG_ITEM_REFERENCE",
        "",
    ).strip()

    if not item_reference:
        return workqueue

    items = workqueue.get_item_by_reference(
        reference=item_reference,
        status=WorkItemStatus.NEW,
    )

    if not items:
        raise RuntimeError(
            f"Ingen NEW-items fundet med reference: {item_reference}"
        )

    item = items[0]

    item.update_status(
        WorkItemStatus.IN_PROGRESS.value,
        "Startet via lokal debugkørsel",
    )

    return [item]


async def process_workqueue(workqueue: Workqueue, debug: bool, test: bool = False):
    if not LIVE:
        raise RuntimeError('UDK_LIVE=false. Worker er blokeret.')

    credential = Credential.get_credential(ACADRE_CREDENTIAL_NAME)

    session = BrowserSession(headless=os.getenv('HEADLESS', 'true').lower() == 'true', debug=debug, http_credentials={'username': credential.username, 'password': credential.password})

    await session.start()

    try:
        page = await session.new_page()

        for item in _vaelg_items_til_behandling(workqueue):
            with item:
                try:
                    # Oprydning ved succes, fejl, manuel behandling og defer.
                    with TemporaryDirectory(prefix='udk-') as folder:
                        finished = await behandel_page(item, session, page, folder, test=test)

                    if not finished:
                        due = (datetime.now(timezone.utc) + timedelta(minutes=DEFER_MINUTES)).isoformat()

                        update_item_data(item.data, item=item, defer=due)

                        item.update_status(WorkItemStatus.PENDING_USER_ACTION, 'Afventer Digital Post-kvittering')

                        continue

                    # Completed er status, ikke en ekstra state.
                    update_item_data(item.data, item=item, status='Completed', status_code='Færdig')

                    item.complete('Completed')

                except (WorkItemError, NotImplementedError) as error:
                    item.fail(str(error))

                except Exception:
                    logger.exception('Uventet fejl i UDK-item')

                    try:
                        await session.screenshot(page, 'udk_hard_exception', always=True)

                    except Exception:
                        logger.warning('Screenshot kunne ikke tages')

                    raise

    finally:
        await session.close()


if __name__ == '__main__':
    debug = '--debug' in sys.argv
    queue_mode = '--queue' in sys.argv
    test = '--test' in sys.argv

    if test:
        raise ValueError('Teststop er endnu ikke aktiveret; brug isoleret testkø')

    ats = AutomationServer.from_environment()
    workqueue = ats.workqueue()

    if queue_mode:
        asyncio.run(populate_queue(workqueue, debug=debug))

    else:
        asyncio.run(process_workqueue(workqueue, debug=debug, test=test))