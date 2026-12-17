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


async def behandel_page(item, session, page, test: bool = False):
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

    # ==========================================================
    # 🧠 STATES
    # ==========================================================
    class States:
        SEND_BREV = "1.0 Brev sendt"
        JOURNALISER_BREV = "1.5 Brev journaliseret"
        AFSLUT_SAG = "2.0 Sag afsluttet"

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

    # ==========================================================
    step = "SEND_BREV"
    # ==========================================================
    state = getattr(States, step)

    if mangler_state(state, step):
        if await test_stop("SEND_BREV", item, test=test):
            log_step(step, "Start")
            if INDSÆT Modul og funktion(item):
                log_step(step, f'ID sat: {data["box"]["brev_sendt_id"]}')
                update_item_data(data, item=item)
                set_state(state)

    # ==========================================================
    step = "JOURNALISER_BREV"
    # ==========================================================
    state = getattr(States, step)

    if mangler_state(state, step):
        log_step(step, "Start")
        if INDSÆT_FILNAVN og FUNKTION(item):
            log_step(step, f'ID sat: {data["box"]["journal_id"]}')
            update_item_data(data, item=item)
            set_state(state)

    # ==========================================================
    step = "AFSLUT_SAG"
    # ==========================================================
    state = getattr(States, step)

    if mangler_state(state, step):
        log_step(step, "Start")
        if INDSÆT_FILNAVN og FUNKTION(item):
            log_step(step, f'ID sat: {data["box"]["afslutnings_id"]}')
            update_item_data(data, item=item)
            set_state(state)
