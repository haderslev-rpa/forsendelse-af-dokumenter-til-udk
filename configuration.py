import os
PROCESS_NAME = "forsendelse-af-dokumenter-til-udk"
MAILBOX = "udkskanning@haderslev.dk"
MAIL_FOLDER = "inbox"
DELETED_FOLDER = "deleteditems"
SHAREPOINT_SITE = "Automatisering"
SHAREPOINT_LIBRARY = "Dokumenter"
MAIN_DOCUMENT = "Hovedbrev.pdf"
MAIN_DOCUMENT_PATH = "RPA - Processer/forsendelse-af-dokumenter-til-udk/Hovedbrev/Hovedbrev.pdf"
UDK_CVR = "33236239"
SUBJECT = "Bedes videresendes til Udbetaling Danmark"
DIGITAL_POST_QUEUE_ID = 13
DEFER_MINUTES = 15
ATTACHMENT_RETRIES = 5
ATTACHMENT_RETRY_SECONDS = 5
ACADRE_CREDENTIAL_NAME = "DIRXHP"
ACADRE_CASE_TYPE = "BGSAG"
ACADRE_OWNER = "Divadt"
ACADRE_UNIT = "Borgerservice"
ACADRE_KLE = "85.10.00"
ACADRE_FACET = "G01"
ACADRE_ACCESS = "BS - Borgersag"
ACADRE_RETENTION = "Kasseres efter 5 år"
ACADRE_DOCUMENT_TITLE = "Fil sendt til UDK"
ACADRE_DOCUMENT_CASEWORKER = "Lone Alvilda Hundevadt"
ACADRE_DOCUMENT_CATEGORY = "Andet - Andet"
# Skal bekræftes i Acadre før produktionskørsel.
ACADRE_PUBLIC_ACCESS_VALUE = os.getenv("ACADRE_PUBLIC_ACCESS_VALUE", "")
LIVE = os.getenv("UDK_LIVE", "false").lower() == "true"


# ------------------------------------------------------------
# ACADRE - OPRETTELSE AF BORGERSAG
# ------------------------------------------------------------

ACADRE_CASE_STATUS = "B"
ACADRE_CASE_CONTENT = "Dokumentation til UDK + forsendelseskvittering"

ACADRE_CASE_SUBJECT_CODE = "85.10.00"
ACADRE_CASE_FACET_CODE = "G01"

ACADRE_CASE_ACCESS_CODE = "BS"
ACADRE_CASE_RETENTION_CODE = "K5"

ACADRE_CASE_RESPONSIBLE_EMPLOYEE = "Divadt"
ACADRE_CASE_RESPONSIBLE_UNIT_ID = "5283"
ACADRE_CASE_RESPONSIBLE_UNIT_NAME = "Borgerservice"

# Skal bekræftes i Acadre.
ACADRE_CASE_PUBLIC_ACCESS_VALUE = os.getenv(
    "ACADRE_CASE_PUBLIC_ACCESS_VALUE",
    "",
)

ACADRE_CASE_TIMEOUT_MS = 120_000