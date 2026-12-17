# Forsendelse af dokumenter til UDK

## Formål

Robotten automatiserer forsendelse af dokumenter til Udbetaling
Danmark (UDK) samt efterfølgende journalisering i Acadre.

Processen erstatter den tidligere Blue Prism-robot og er udviklet
i Python med Automation Server, Playwright og Haderslev Kommunes
fælles RPA-objects.

Robotten henter indgående mails fra Borgerservices postkasse,
identificerer borgeren, klargør dokumenterne og sender dem til
Udbetaling Danmark via Digital Post.

Efter afsendelsen oprettes en borgersag i Acadre, dokumenterne
journaliseres, sagen afsluttes, og den oprindelige mail slettes.

## Procesdiagram

```mermaid
flowchart TD
    START([Start]) --> MODE{Queue-mode?}

    MODE -->|Ja| P1[Hent mails fra Outlook]
    P1 --> P2[Dan reference af modtagelsestid og brødtekst]
    P2 --> P3{Findes item allerede i ATS?}
    P3 -->|Ja| P5{Flere mails?}
    P3 -->|Nej| P4[Opret work item]
    P4 --> P5
    P5 -->|Ja| P1
    P5 -->|Nej| END1([Producer afsluttet])

    MODE -->|Nej| W1[Hent næste work item]
    W1 --> W2[Hent mail fra Outlook]
    W2 --> W3[Find CPR i mailens brødtekst]
    W3 --> W4[Kontrollér borger via Datafordeler]

    W4 --> W5{Borger fundet?}

    W5 -->|Nej| ERR[Fejlhåndtering]
    W5 -->|Ja| W6[Download PDF-bilag]
    W6 --> W7[Hent hovedbrev fra SharePoint]

    W7 --> S1{State 1.0 findes?}
    S1 -->|Nej| A1[Send Digital Post til UDK]
    A1 --> T1[1.0 Digital Post afsendt]
    T1 --> S2
    S1 -->|Ja| S2

    S2{State 2.0 findes?}
    S2 -->|Nej| A2[Opret borgersag i Acadre]
    A2 --> T2[2.0 Acadre Sag oprettet]
    T2 --> S3
    S2 -->|Ja| S3

    S3{State 3.0 findes?}
    S3 -->|Nej| A3[Importér dokumenter i Acadre]
    A3 --> T3[3.0 Fil er importeret i Acadre Sag]
    T3 --> S4
    S3 -->|Ja| S4

    S4{State 4.0 findes?}
    S4 -->|Nej| A4[Afslut Acadre-sag]
    A4 --> T4[4.0 Sag er afsluttet]
    T4 --> S5
    S4 -->|Ja| S5

    S5{State 5.0 findes?}
    S5 -->|Nej| A5[Slet mail fra Outlook]
    A5 --> T5[5.0 Mail slettet]
    T5 --> CLEAN
    S5 -->|Ja| CLEAN

    CLEAN[Slet midlertidige filer]
    CLEAN --> COMPLETE[Status Completed]
    COMPLETE --> NEXT{Flere items?}
    NEXT -->|Ja| W1
    NEXT -->|Nej| END2([Worker afsluttet])

    ERR --> CLEANERR[Slet midlertidige filer]
    CLEANERR --> FAILED([Fejl registreres i ATS])

    classDef state fill:#dbeafe,stroke:#2563eb,color:#172554
    classDef success fill:#dcfce7,stroke:#16a34a,color:#14532d
    classDef error fill:#fee2e2,stroke:#dc2626,color:#7f1d1d

    class T1,T2,T3,T4,T5 state
    class COMPLETE,END1,END2 success
    class ERR,CLEANERR,FAILED error
```

Diagrammet viser det tilsigtede produktionsflow. Ved fejl i et
procestrin må efterfølgende afhængige handlinger ikke gennemføres.

## Procesbeskrivelse

### Producer - Populate queue

Producer-delen henter mails fra følgende postkasse:

`udkskanning@haderslev.dk`

For hver mail dannes en læsbar reference bestående af mailens
modtagelsestidspunkt og brødtekst.

Robotten kontrollerer, om referencen allerede findes i Automation
Server, inden der oprettes et nyt work item.

Mailen slettes ikke under populate queue.

### Worker - Behandling af work items

Worker-delen behandler ét work item ad gangen.

Mailens brødtekst anvendes som input til CPR-udtrækket.
Borgerens oplysninger kontrolleres via Datafordeler.

Mailens PDF-bilag downloades til en midlertidig mappe.
Det fælles hovedbrev hentes fra SharePoint.

Herefter gennemføres de fem stateområder.

### 1.0 Digital Post afsendt

Robotten sender hovedbrev og relevante bilag til Udbetaling Danmark
via Digital Post.

| Indstilling | Værdi |
|---|---|
| Modtager | Udbetaling Danmark |
| CVR | 33236239 |
| Digital Post-kø | 13 |
| Emne | Bedes videresendes til Udbetaling Danmark |

Afsendelsesoplysninger gemmes i work itemets box.

State sættes først, når afsendelsen er bekræftet.

### 2.0 Acadre Sag oprettet

Robotten opretter en CPR-tilknyttet borgersag i Acadre.

Borgeren findes via `get_contact_by_cpr()` og tilknyttes som
primær sagspart.

Sagen oprettes via `create_citizen_case_via_api()` fra `q-acadre`.

| Felt | Værdi |
|---|---|
| Sagstype | BGSAG |
| Sagsstatus | B - Under behandling |
| Sagspart | Borgerens CPR |
| Sagstitel | Genereres automatisk af Acadre |
| Sagsindhold | Dokumentation til UDK + forsendelseskvittering |
| KLE | 85.10.00 |
| Facet | G01 |
| Aktindsigt | Åben |
| Kassationskode | K5 - Kasseres efter 5 år |
| Slettekode | Acadres egen værdi |
| Adgangskode | BS - Borgersag |
| Sagsansvarlig | Divadt |
| Ansvarlig enhed | Borgerservice |
| Sagsdato | Dags dato |

Sagsansvarliges tekniske ID findes via Acadres brugeropslag.

Slettekoden overskrives ikke af robotten.

Det returnerede `case_id` og `case_url` gemmes i work itemets box.

Den tekniske værdi for aktindsigt Åben skal bekræftes inden
produktionskørsel.

### 3.0 Fil er importeret i Acadre Sag

Robotten importerer dokumenterne på den oprettede borgersag.

| Felt | Værdi |
|---|---|
| Dokumenttitel | Fil sendt til UDK |
| Dokumenttype | U - Udgående |
| Dokumentkategori | Andet - Andet |
| Sagsbehandler | Lone Alvilda Hundevadt |
| Dokumentstatus | J - Journaliseret |
| Adgangskode | BS - Borgersag |
| Dokumentdato | Dags dato |
| Journaldato | Dags dato |

Dokumenternes tekniske ID'er gemmes i work itemets box.

Allerede bekræftede dokumentimporter springes over ved genkørsel.

### 4.0 Sag er afsluttet

Når alle relevante dokumenter er journaliseret, afsluttes
borgersagen i Acadre.

Robotten anvender funktionen `change_case_status()` fra `q-acadre`.

Sagsstatus ændres fra B til A.

State sættes først, når Acadre har bekræftet statusændringen.

### 5.0 Mail slettet

Når afsendelse, sagsoprettelse, dokumentimport og sagsafslutning
er gennemført, slettes den oprindelige mail fra Outlook.

Mailen må ikke slettes, hvis et tidligere påkrævet procestrin
ikke er gennemført.

## States og tags

Automation Server anvender følgende fem states som grundlag
for genoptagelse af processen.

| State | Tag | Beskrivelse |
|---|---|---|
| 1.0 | Digital Post afsendt | Afsendelsen er bekræftet |
| 2.0 | Acadre Sag oprettet | Borgersagen er oprettet |
| 3.0 | Fil er importeret i Acadre Sag | Dokumenterne er journaliseret |
| 4.0 | Sag er afsluttet | Acadre-sagen er afsluttet |
| 5.0 | Mail slettet | Den oprindelige mail er slettet |

Der anvendes ikke yderligere permanente processtates.

`Completed` er udelukkende en status og ikke et state eller tag.

## Systemintegrationer

| System | Anvendelse |
|---|---|
| Automation Server | Work queue, credentials, states og status |
| Outlook | Hentning af mails og bilag samt sletning |
| Datafordeler | Kontrol af borgeroplysninger |
| SharePoint | Hentning af hovedbrev |
| Digital Post | Forsendelse til Udbetaling Danmark |
| Acadre | Sagsoprettelse, journalisering og afslutning |
| Playwright | Autentificering og kommunikation med Acadre |
| q-haderslev-vbo | Fælles hjælpefunktioner og BrowserSession |

## SharePoint

Hovedbrevet hentes fra følgende placering:

| Indstilling | Værdi |
|---|---|
| Site | Automatisering |
| Dokumentbibliotek | Dokumenter |
| Mappe | RPA - Processer/forsendelse-af-dokumenter-til-udk/Hovedbrev |
| Fil | Hovedbrev.pdf |

Hovedbrevet hentes ved behandling, så robotten anvender den
tilgængelige version fra SharePoint.

## Centrale filer

| Fil | Ansvar |
|---|---|
| main.py | Producer, worker, browserstyring og ATS-status |
| behandel.py | Procesflow og de fem stateområder |
| configuration.py | Ændringsbare procesindstillinger |
| acadre_service.py | Borgersagsoprettelse, dokumentimport og afslutning |
| .env | Miljøvariabler og ATS-forbindelse |
| pyproject.toml | Python-afhængigheder |
| uv.lock | Låste versioner af afhængigheder |
| README.md | Procesdokumentation |

Forretningslogik placeres i handlingsmodulerne og ikke i main.py.

## Automation Server

### Box

Work itemets arbejdsdata gemmes i:

```python
item.data["box"]
```

Box anvendes blandt andet til:

- Mailreference og mailidentifikation.
- CPR og nødvendige borgeroplysninger.
- Digital Post-afsendelsesoplysninger.
- Acadre case_id.
- Acadre case_url.
- Journaliserede dokumenters ID'er.
- Oplysninger om påbegyndte eksterne handlinger.

### Genkørsel

Processen er state-styret.

Ved genkørsel kontrollerer robotten, hvilke trin der allerede
er gennemført.

Bekræftede handlinger skal ikke gentages.

Hvis en ekstern handling er påbegyndt, men resultatet ikke
er bekræftet, skal handlingen afklares inden genkørsel.

Dette er især vigtigt ved:

- Digital Post-afsendelse.
- Oprettelse af Acadre-sager.
- Dokumentimport.
- Sletning af mails.

Formålet er at undgå dubletter og tab af dokumentation.

## Installation

Projektet anvender Python 3.13 og uv.

```bash
uv sync
```

Ved opdatering af q-acadre:

```bash
uv lock --upgrade-package q-acadre
uv sync
```

## Kørsel

### Producer

Opret nye work items i Automation Server:

```bash
uv run python main.py --queue
```

### Worker

Behandl eksisterende work items:

```bash
uv run python main.py
```

### Lokal debugging

```bash
uv run python main.py --debug
```

Debugging kan foretages direkte i Visual Studio Code via SSH
til Ubuntu-serveren.

## Miljøvariabler

Eksempel på centrale miljøvariabler:

```dotenv
ATS_URL=http://robot01:8000
ATS_TOKEN=
ATS_WORKQUEUE_OVERRIDE=

HEADLESS=false
UDK_LIVE=false
ACADRE_PUBLIC_ACCESS_VALUE=
ACADRE_CASE_PUBLIC_ACCESS_VALUE=
```

ATS_TOKEN må ikke gemmes i Git.

Bevar projektets øvrige nødvendige miljøvariabler.

## Test og produktionskørsel

### Dry run

```dotenv
UDK_LIVE=false
```

Anvendes under udvikling og integrationstest.

Dry run må ikke gennemføre permanente handlinger eller sætte
states for handlinger, der kun er simuleret.

Inden samlet worker-test skal det verificeres, at dry run
ikke kan føre til mail-sletning eller Completed-status.

### Produktionskørsel

```dotenv
UDK_LIVE=true
```

Aktiveres først, når alle systemintegrationer og den samlede
proces er verificeret.

## Fejlhåndtering og oprydning

Midlertidige PDF-filer og øvrige downloadede bilag slettes
efter hvert item, også hvis behandlingen fejler.

Den oprindelige Outlook-mail bevares, indtil de nødvendige
procestrin er gennemført.

Ved fejl sættes der ikke state for det fejlede procestrin.

Automation Server håndterer fejlregistrering og genkørsel.

## Teststatus

| Funktionalitet | Status |
|---|---|
| Outlook-mailaflæsning | Testet |
| Populate queue | Testet |
| CPR-udtræk | Testet |
| Datafordeler | Testet |
| Download af PDF-bilag | Testet |
| Hentning af hovedbrev | Testet |
| Oprydning af midlertidige filer | Testet |
| Digital Post | Testet med simuleret afsendelse |
| Acadre CPR-opslag | Implementeret, afventer integrationstest |
| Acadre borgersagsoprettelse | Implementeret, afventer integrationstest |
| Acadre dokumentimport | Implementeret |
| Acadre sagsafslutning | Implementeret |
| Outlook-mail-sletning | Implementeret |
| Samlet produktionsflow | Afventer test |

## Teknologi

- Python 3.13
- Async Python
- Playwright
- Automation Server
- REST API
- Microsoft Outlook
- Microsoft SharePoint
- Digital Post
- Datafordeler
- Acadre
- uv

## Repository-tags

`rpa` `python` `playwright` `automation-server` `udk`
`udbetaling-danmark` `digital-post` `acadre` `outlook`
`sharepoint` `datafordeler` `borgerservice`
`journalisering` `blue-prism-migration` `haderslev-kommune`