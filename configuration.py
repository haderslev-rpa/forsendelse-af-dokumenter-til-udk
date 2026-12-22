import os
from dotenv import load_dotenv

load_dotenv()

# ------------------------------------------------------------
# PROCES
# ------------------------------------------------------------

PROCESS_NAME = "forsendelse-af-dokumenter-til-udk"

# ------------------------------------------------------------
# OUTLOOK
# ------------------------------------------------------------

MAILBOX = "udkskanning@haderslev.dk"
MAIL_FOLDER = "inbox"
DELETED_FOLDER = "deleteditems"

BORGERGUIDE_MAIL = "borgerguide@haderslev.dk"

ATTACHMENT_RETRIES = 5
ATTACHMENT_RETRY_SECONDS = 5

# ------------------------------------------------------------
# SHAREPOINT
# ------------------------------------------------------------

SHAREPOINT_SITE = "Automatisering"
SHAREPOINT_LIBRARY = "Dokumenter"

MAIN_DOCUMENT = "Hovedbrev.pdf"

MAIN_DOCUMENT_PATH = (
    "RPA - Processer/"
    "forsendelse-af-dokumenter-til-udk/"
    "Hovedbrev/Hovedbrev.pdf"
)

# ------------------------------------------------------------
# DIGITAL POST
# ------------------------------------------------------------

UDK_CVR = "33236239"
SUBJECT = "Bedes videresendes til Udbetaling Danmark"
DIGITAL_POST_QUEUE_ID = 13

# ------------------------------------------------------------
# ACADRE
# ------------------------------------------------------------

ACADRE_CREDENTIAL_NAME = "DIRXFRI"
ACADRE_CASE_TYPE = "BGSAG"
ACADRE_OWNER = "Divadt"
ACADRE_UNIT = "Borgerservice"
ACADRE_KLE = "85.10.00"
ACADRE_FACET = "G01"
ACADRE_ACCESS = "BS - Borgersag"
ACADRE_RETENTION = "Kasseres efter 5 år"

# ------------------------------------------------------------
# ACADRE - DOKUMENTIMPORT
# ------------------------------------------------------------

ACADRE_DOCUMENT_TITLE = "Fil sendt til UDK"
ACADRE_DOCUMENT_CASEWORKER = "Lone Alvilda Hundevadt"
ACADRE_DOCUMENT_CATEGORY = "Andet - Andet"
ACADRE_PUBLIC_ACCESS_VALUE = "3"

# ------------------------------------------------------------
# ACADRE - OPRETTELSE AF BORGERSAG
# ------------------------------------------------------------

ACADRE_CASE_STATUS = "B"

ACADRE_CASE_CONTENT = "Dokumentation til UDK - "

ACADRE_CASE_SUBJECT_CODE = "85.10.00"

ACADRE_CASE_SUBJECT_TEXT = (
    "85.10.00 - Databeskyttelse i almindelighed"
)

ACADRE_CASE_FACET_CODE = "G01"
ACADRE_CASE_FACET_TEXT = "G01 - Generelle sager"

ACADRE_CASE_ACCESS_CODE = "BS"
ACADRE_CASE_RETENTION_CODE = "K5"

ACADRE_CASE_RESPONSIBLE_EMPLOYEE = (
    "divadt - Lone Alvilda Hundevadt"
)

ACADRE_CASE_RESPONSIBLE_UNIT_ID = "5283"
ACADRE_CASE_RESPONSIBLE_UNIT_NAME = "Borgerservice"

# Aktindsigt: Åben
ACADRE_CASE_PUBLIC_ACCESS_VALUE = "3"

ACADRE_CASE_TIMEOUT_MS = 120_000

# ------------------------------------------------------------
# PRODUKTION / TEST
# ------------------------------------------------------------

LIVE = True

# ------------------------------------------------------------
# LOGGING
# ------------------------------------------------------------

DETAILED_LOGGING = False