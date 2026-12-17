from outlook_service import hent_bilag, slet_mail
from cpr_service import find_cpr, kontroller_cpr
from digitalpost_service import bestil_digital_post, bekraeft_digital_post
from acadre_service import opret_acadre_sag, journaliser_dokumenter, afslut_acadre_sag
from automation_server_client import WorkItemError
from configuration import LIVE
# ==========================================================
# BINDENDE REGLER FOR AI: BEHANDEL OG STATEOMRÅDER
# ==========================================================
# Gælder for behandel.py og alle behandel_<type>.py med stateområder.
#
# 1. BEVAR SKABELONEN
#    Bevar eksisterende hjælpetekst, kommentarer, standardhjælpere,
#    stateværdier og rækkefølgen af eksisterende trin. Ændr kun det,
#    brugeren har bedt om. Omdøb ikke gemte states.
#
# 2. KOPIÉR STATEOMRÅDETS START PRÆCIST
#    Brug SEND_BREV nedenfor som facit: skillelinje, step, skillelinje,
#    state = getattr(States, step), blanklinje og if mangler_state(state, step):
#    Kun navnet i step = "..." varierer. Bevar indrykningen. Placér
#    trinnets betingelser og kald inde i if-blokken. Erstat ikke
#    stateområder med en løkke, en tabel eller en generisk trinrunner.
#
# 3. BEHANDEL STYRER FLOWET; HANDLINGSMODULET UDFØRER TRINNET
#    Hvert stateområde skal kalde en funktion i en anden .py-fil.
#    Læg søgning, validering, forretningsregler, API-kald og længere
#    Playwright-forløb dér. Tilføj ikke nye proces- eller hjælpefunktioner
#    i behandel-filerne. Bevar mangler_state(), set_state() og log_step().
#    DEMO: eksempel_brevtrin.py simulerer handlinger. Genbrug mønsteret,
#    ikke de faste id'er eller demofunktionerne, i en rigtig robot.
#
# 4. SÆT KUN STATE EFTER BEKRÆFTET GENNEMFØRELSE
#    For et trin med to udfald: True betyder, at trinnets mål er nået;
#    False betyder, at målet ikke er nået, fx på grund af en forretningsregel.
#    Behandel kalder set_state(state) ved bekræftet gennemførelse.
#    Handlingsmodulet sætter ikke state og beslutter ikke næste trin.
#    Vis aftalte spring eller afhængigheder i procesflowet. Et False
#    er ikke i sig selv en fejl, manuel opgave eller ændring af itemstatus.
#    Ændr ikke pause, itemstatus eller afslutning uden særskilt aftale.
#
# 5. HOLD TESTSTOP I DEN BEHANDEL-FIL, DER EJER TRINNET
#    Foreslå relevante teststop. Brugeren beslutter, hvilke der tilføjes.
#    Anbefalet placering: inde i statekontrollen, lige før handlingen.
#    En anden placering kan aftales for det konkrete trin.
#    Teststoppets True giver kun lov til at forsøge handlingen.
#    Teststoppets False betyder: intet handlingskald, ingen state og
#    intet return fra behandel_page(). Næste område vurderes som normalt.
#    Flyt aldrig test_stop() ind i handlingsmodulet.
#
# 6. ÉN BEHANDEL-FIL ER STANDARD
#    Brug én fil, hvis itemtyperne kun adskiller sig ved et parameter
#    eller et enkelt ekstra trin. Foreslå behandel_<type>.py, når
#    forløbene er lettere at læse hver for sig.
#    Med vejfiler er behandel.py stadig eneste indgang fra main.py.
#    Vælg én vej ud fra det aftalte felt i box. Send samme item,
#    session, page og test videre. Aftal håndtering af ukendt type.
#    Vejfiler må ikke kalde hinanden. Genbrug fælles handlingsmoduler.
#    Genbrug kun en stateværdi, hvis den betyder samme gennemførte
#    handling. To forskellige breve kræver hver sin state.
#
# KONTROL FØR AFLEVERING
# Sammenlign med originalen: hjælpetekst og eksisterende layout er
# bevaret, hvert stateområde følger formatet, og der er ingen nye
# hjælpefunktioner eller ændringer i itemstatus. Ret afvigelser før
# aflevering. Spørg brugeren, hvis et krav ikke kan følges.
# ==========================================================

# ==========================================================
# MANUEL DEBUG AF ENKELTE HANDLINGER
# ==========================================================
#
# Alle handlingsmoduler skal så vidt muligt have funktioner,
# der kan kaldes direkte fra VS Code Debug Console.
#
# Formål:
# - Teste ét bestemt trin uden at gennemløbe hele processen.
# - Bruge eksisterende data fra item.data["box"].
# - Undgå at fjerne eller manipulere med gemte states.
# - Kunne gentage en handling, når det er forsvarligt.
#
# AI skal ved ønsker om manuel test:
# 1. Finde den eksisterende funktion i handlingsmodulet.
# 2. Vise den præcise kommando til Debug Console.
# 3. Bruge data fra det aktuelle ATS-item.
# 4. Forklare om kaldet ændrer eksterne data eller sender noget.
# 5. Foretrække rene læse- og genereringsfunktioner.
#
# Testkald må ikke automatisk sætte processtates.
# Handlinger med afsendelse, sletning eller journalisering
# må ikke genkøres uden kontrol af tidligere udførelse.
#
# Bevar den normale state-styrede proces uændret.


from q_haderslev_vbo.diverse.test_stop import test_stop


async def behandel_page(item, session, page, folder, test: bool = False):
    """
    VALGFRIT EKSEMPEL: FLERE VEJFILER (KUN TEKST)
    Brug kun dette mønster, når der er aftalt separate forløb.
    I den variant vælger hovedfilen én vej i stedet for selv at køre
    vejens stateområder. Bevar hjælpeteksten i hovedfilen.

    Eksempel: Borgervejen klargør et borgerbrev, sender og journaliserer.
    Myndighedsvejen finder først bilag, sender og registrerer en svarfrist.
    Begge vejfiler kalder samme afsendelsesfunktion i handlingsmodulet.
    Hver vejfil beholder det faste stateformat og egne aftalte teststop.

    # Eksempel på indhold i hovedfilens behandel_page():
    item_type = item.data.get("box", {}).get("type")
    if item_type == "borger":
        await behandel_borger.behandel_page(item, session, page, test=test)
    elif item_type == "myndighed":
        await behandel_myndighed.behandel_page(item, session, page, test=test)
    else:
        # Eksempel, ikke en fast regel for fejlhåndtering.
        raise ValueError(f"Ukendt itemtype: {item_type!r}")

    Importér vejfilerne i hovedfilen, hvis mønsteret tages i brug.
    Feltnavn og typeværdier skal passe til den konkrete proces.

    KORT EKSEMPEL: HANDLINGSMODULET (KUN TEKST)
    SEND_BREV nedenfor kalder send_brev() i eksempel_brevtrin.py:

        def send_brev(item) -> bool:
            item.data["box"]["brev_sendt_id"] = 123  # Kun demo
            return True

    Det simulerer en gennemført handling. I en rigtig robot returneres
    True først efter bekræftet afsendelse og False ved et aftalt udfald,
    hvor brevet ikke sendes. En teknisk fejl må ikke skjules som False.
    Brug def til synkron kode og async def med await til asynkron kode.

    PLAYWRIGHT – NY STANDARD (VIGTIGT):

    - BrowserSession (objekt – browser-livscyklus) oprettes i main.py
    - session gives IND i behandel_page som parameter
    - behandel_page må:
        ✅ bruge page.goto() (funktion – navigér)
        ✅ tage screenshots via await session.recorder.screenshot(page=page,"cura_efter_login",always=True)
        ✅ tage optage video via await session.recorder.start_recording(page=page, 10)
    - behandel_page må IKKE:
        ❌ oprette BrowserSession
        ❌ lukke session eller browser
        ❌ bruge session.new_page() (funktion – ny fane) (kan godt være undtagelser)
        ❌ have try/except/finally for Playwright
        ❌Exception-håndtering, screenshots ved fejl og session.close() åndteres ALTID i main.py.

    SHAREPOINT LIST INTEGRATION
    from q_haderslev_vbo.automation_server.ats_sharepoint import (
    hent_sharepoint_list_item_til_box,
    gem_sharepoint_list_item_til_box
    )

    # HENT
    hent_sharepoint_list_item_til_box(
        site_name="Automatisering",
        list_name="Test - Rune",
        list_item_id=item.data["box"]["sharepoint"]["id"],
        item=item
    )

    # GEM (UPDATE)
    gem_sharepoint_list_item_til_box(
        site_name="Automatisering",
        list_name="Test - Rune",
        sharepoint_data={
            "id": item.data["box"]["sharepoint"]["id"],
            "Robot kommentar": "Sag afsluttet"
        },
        item=item
)
    behandel_page(item, session, page):

    Eksempel på hvordan sharepoint kan bruges
  1. Læs data = item.data
  2. Sørg for at box findes
  3. (Evt.) hent SharePoint ind i box.sharepoint
  4. Brug box + box.sharepoint til logik
  5. Når noget ændres:
       - opdatér box (lokalt)
       - gem i SharePoint (via gem_..._til_box)
  6. Opdatér states/status
  7. Lad ATS gemme item.data

    TESTSTOP (VEJLEDNING TIL AI)
    - Send altid test=test med. Uden --test fortsætter teststoppet
      uden brugerinput. --test er ikke en tørkørsel.
    - Med --test: 1 = fortsæt, 2 = indlæs JSON-testdata og fortsæt,
      3 = spring kun handlingen over.
    - JSON-testdata fra tests_local/<NAVN>.json flettes ind i
      item.data["box"]. Læs relevante værdier efter teststoppet.
    - Note: De fleste objects forventes at få et separat break, som kan aktiveres med True i deres input.
    - Se det ene aktive teststop ved SEND_BREV nedenfor.
    """
    from q_haderslev_vbo.automation_server.ats_update_item_data import update_item_data
    from q_haderslev_vbo.automation_server.ats_find_state import find_state
    import logging
    logger = logging.getLogger(__name__)

    data = item.data

    class States:
        BEKRAEFT_DIGITAL_POST = "1.0 Digital Post afsendt"
        OPRET_ACADRE_SAG = "2.0 Acadre Sag oprettet"
        JOURNALISER_DOKUMENTER = "3.0 Fil er importeret i Acadre Sag"
        AFSLUT_ACADRE_SAG = "4.0 Sag er afsluttet"
        SLET_MAIL = "5.0 Mail slettet"
    # ==========================================================
    # 🔁 HELPERS
    # ==========================================================
    def mangler_state(state, step):
        states = data.get("state", [])

        match = next((s for s in states if state in s), None)

        if match:
            log_step(step, f'Skip "{match}"')
            return False

        return True

    def set_state(state):
        update_item_data(data, item=item, state=state)

    def log_step(step, text):
        logger.info(f"[{step}] {text}")

    if not LIVE:
        raise WorkItemError("UDK_LIVE=false. Ingen produktionshandlinger tilladt.")
    box = data["box"]
    files = []

    # CPR og bilag er klargøring, ikke permanente states.
    # Genhent kun bilag, når de stadig skal bruges.
    if (mangler_state(States.BEKRAEFT_DIGITAL_POST, "BEKRAEFT_DIGITAL_POST")
        or mangler_state(States.JOURNALISER_DOKUMENTER, "JOURNALISER_DOKUMENTER")):
        if not box.get("cpr"):
            if not await find_cpr(item):
                raise WorkItemError("Manuel 1: CPR ikke entydigt")
            if not await kontroller_cpr(item):
                raise WorkItemError("Manuel 1: CPR findes ikke")
        else:
            if not await kontroller_cpr(item):
                raise WorkItemError("Manuel 1: CPR findes ikke")
        files = await hent_bilag(item, folder)
        if not files:
            raise WorkItemError("Manuel 2: Ingen PDF-bilag")
        manifest = [{k: f[k] for k in ("id", "name", "sha256")} for f in files]
        if box.get("bilag") and box["bilag"] != manifest:
            raise WorkItemError("Bilag ændret siden første behandling")
        update_item_data(data, item=item, box_updates={"bilag": manifest})

    # ==========================================================
    step = "BEKRAEFT_DIGITAL_POST"
    # ==========================================================
    state = getattr(States, step)

    if mangler_state(state, step):
        log_step(step, "Start")
        # Bestillings-ID gemmes i box, ikke som selvstændig state.
        if not box.get("forsendelses_id"):
            if not await bestil_digital_post(item, files):
                raise WorkItemError("Digital Post ikke bestilt")
            update_item_data(data, item=item)
        if await bekraeft_digital_post(item):
            set_state(state)
        else:
            return False

    # ==========================================================
    step = "OPRET_ACADRE_SAG"
    # ==========================================================
    state = getattr(States, step)

    if mangler_state(state, step):
        log_step(step, "Start")
        if await opret_acadre_sag(item, session, page):
            set_state(state)
        else:
            raise WorkItemError('Manuel 3: Acadre-sag ikke oprettet')

    # ==========================================================
    step = "JOURNALISER_DOKUMENTER"
    # ==========================================================
    state = getattr(States, step)

    if mangler_state(state, step):
        log_step(step, "Start")
        if await journaliser_dokumenter(item, session, page, files):
            set_state(state)
        else:
            raise WorkItemError('Journalisering ikke gennemført')

    # ==========================================================
    step = "AFSLUT_ACADRE_SAG"
    # ==========================================================
    state = getattr(States, step)

    if mangler_state(state, step):
        log_step(step, "Start")
        if await afslut_acadre_sag(item, session, page):
            set_state(state)
        else:
            raise WorkItemError('Sag ikke afsluttet')

    # ==========================================================
    step = "SLET_MAIL"
    # ==========================================================
    state = getattr(States, step)

    if mangler_state(state, step):
        log_step(step, "Start")
        if await slet_mail(item):
            set_state(state)
        else:
            raise WorkItemError('Mail ikke flyttet')

    return not mangler_state(States.SLET_MAIL, "SLET_MAIL")
