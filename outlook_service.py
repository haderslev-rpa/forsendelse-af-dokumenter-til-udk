import asyncio
import hashlib
from pathlib import Path
from q_outlook_api.functionality.mail_api import get_mails, get_attachments, move_mail
from configuration import MAILBOX, MAIL_FOLDER, DELETED_FOLDER, ATTACHMENT_RETRIES, ATTACHMENT_RETRY_SECONDS

def hent_indbakke():
    return get_mails(user_mail=MAILBOX, folder=MAIL_FOLDER, prefer_plain_text=True)

def hent_mail(item):
    matches = [m for m in hent_indbakke() if m['message_id'] == item.data['box']['message_id']]
    if len(matches) != 1:
        raise RuntimeError('Mailen findes ikke entydigt i indbakken.')
    return matches[0]

async def hent_bilag(item, folder):
    for attempt in range(ATTACHMENT_RETRIES):
        try:
            attachments = await asyncio.to_thread(get_attachments, MAILBOX, item.data['box']['message_id'])
            break
        except Exception:
            if attempt + 1 == ATTACHMENT_RETRIES:
                raise
            await asyncio.sleep(ATTACHMENT_RETRY_SECONDS)
    files = []
    for a in attachments:
        name = a['name']
        if not name.lower().endswith('.pdf'):
            continue
        if '/' in name or '\\' in name or name in ('.', '..'):
            raise ValueError('Ugyldigt bilagsnavn')
        content = a['content_bytes']
        if not content.startswith(b'%PDF-'):
            raise ValueError('Bilaget er ikke en PDF')
        path = Path(folder) / name
        if path.exists():
            raise ValueError('Dubleret bilagsnavn')
        path.write_bytes(content)
        files.append({'id': a['id'], 'name': name, 'sha256': hashlib.sha256(content).hexdigest(), 'path': path})
    return files

async def slet_mail(item):
    box = item.data['box']
    # Genoptagelse efter flytning: verificer Internet Message ID i Slettet post.
    mails = await asyncio.to_thread(get_mails, user_mail=MAILBOX, folder=DELETED_FOLDER)
    if box.get('internet_message_id') and any(m.get('internet_message_id') == box['internet_message_id'] for m in mails):
        inbox = await asyncio.to_thread(hent_indbakke)
        if not any(m['message_id'] == box['message_id'] for m in inbox):
            return True
    moved = await asyncio.to_thread(move_mail, MAILBOX, box['message_id'], DELETED_FOLDER)
    return bool(moved.get('message_id'))
