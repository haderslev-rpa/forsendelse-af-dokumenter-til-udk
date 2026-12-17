import re
import asyncio
from outlook_service import hent_mail
from q_datafordeleren_api.functionality.datafordeler_use import get_aktuel_navn_og_adresse

async def find_cpr(item):
    mail = await asyncio.to_thread(hent_mail, item)
    # Brug hele mailens brødtekst, uden emne eller ATS-reference.
    text = mail['body_text']
    numbers = {a+b for a,b in re.findall(r'(?<!\d)([0-9]{6})[- ]?([0-9]{4})(?!\d)', text)}
    if len(numbers) != 1:
        return False
    item.data['box']['cpr'] = numbers.pop()
    return True

async def kontroller_cpr(item):
    result = await asyncio.to_thread(get_aktuel_navn_og_adresse, item.data['box']['cpr'])
    if not isinstance(result, dict) or not isinstance(result.get('findes'), bool):
        raise RuntimeError('Uventet svar fra Datafordeler')
    return result['findes']
