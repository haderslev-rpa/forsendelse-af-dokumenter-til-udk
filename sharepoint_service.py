from urllib.parse import quote
import requests
from q_sharepoint_api.sp_api import get_client
from configuration import SHAREPOINT_SITE, SHAREPOINT_LIBRARY, MAIN_DOCUMENT_PATH

def hent_hovedbrev():
    client = get_client()
    site_id = client.get_site_id(SHAREPOINT_SITE)
    list_id = client.get_list_id(site_id, SHAREPOINT_LIBRARY)
    headers = client.auth.graph_headers()
    response = requests.get(f'{client.base}/sites/{site_id}/lists/{list_id}/drive', headers=headers, timeout=30)
    response.raise_for_status()
    drive_id = response.json()['id']
    path = quote(MAIN_DOCUMENT_PATH, safe='/')
    response = requests.get(f'{client.base}/drives/{drive_id}/root:/{path}:/content', headers=headers, timeout=120)
    response.raise_for_status()
    if not response.content.startswith(b'%PDF-'):
        raise ValueError('Hovedbrev er ikke PDF')
    return response.content
