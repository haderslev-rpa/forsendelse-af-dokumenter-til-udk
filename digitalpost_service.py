import asyncio
from q_digitalpost.digital_post import DigitalPost
from q_digitalpost.models import DeliveryMethod, DigitalPostAttachment
from q_haderslev_vbo.automation_server.ats_find_items_by_box import get_one_workitem_by_box_value
from q_haderslev_vbo.automation_server.ats_update_item_data import update_item_data
from sharepoint_service import hent_hovedbrev
from configuration import PROCESS_NAME, UDK_CVR, SUBJECT, MAIN_DOCUMENT, DIGITAL_POST_QUEUE_ID

def find_forsendelse(item):
    row = get_one_workitem_by_box_value(queue_id=DIGITAL_POST_QUEUE_ID, box_path='source_item_id', value=str(item.id))
    if row and row['data']['box'].get('source_process') != PROCESS_NAME:
        raise RuntimeError('Digital Post reference tilhører anden proces')
    return row

async def bestil_digital_post(item, files):
    box = item.data['box']
    existing = await asyncio.to_thread(find_forsendelse, item)
    if existing:
        box['forsendelses_id'] = existing['data']['box']['forsendelses_id']
        return True
    if box.get('bestilling_startet'):
        raise RuntimeError('Tidligere bestilling uafklaret; kontrollér Digital Post-kø før retry')
    main = await asyncio.to_thread(hent_hovedbrev)
    attachments = [DigitalPostAttachment(content=f['path'].read_bytes(), file_name=f['name']) for f in files]
    update_item_data(item.data, item=item, box_updates={'bestilling_startet': True})
    result = await DigitalPost().send_digital_post(pdf_content=main, file_name=MAIN_DOCUMENT, cpr_or_cvr=UDK_CVR, subject=SUBJECT, source_process=PROCESS_NAME, source_item_id=item.id, delivery_method=DeliveryMethod.ONLY_DIGITAL_POST, attachments=attachments)
    if result.status == 'NOT_SENT':
        update_item_data(item.data, item=item, box_updates={'bestilling_startet': False})
        return False
    if result.status != 'QUEUED' or not result.forsendelses_id:
        raise RuntimeError('Ukendt bestillingsresultat')
    box['forsendelses_id'] = result.forsendelses_id
    return True

async def bekraeft_digital_post(item):
    row = await asyncio.to_thread(find_forsendelse, item)
    if not row:
        raise RuntimeError('Digital Post bestilling mangler')
    box = row['data']['box']
    if box.get('forsendelses_id') != item.data['box']['forsendelses_id']:
        raise RuntimeError('Forsendelses-ID matcher ikke')
    if row['status'] == 'COMPLETED' and box.get('processing_state') == 'DELIVERED':
        item.data['box']['digital_post_kvittering'] = {'forsendelses_id': box['forsendelses_id'], 'completed_at': box.get('completed_at')}
        return True
    if row['status'] == 'FAILED':
        raise RuntimeError('Digital Post fejlet; må ikke genbestilles automatisk')
    return False
