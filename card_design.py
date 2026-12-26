"""Compact card component with preview support and anonymous event callbacks."""
import base64
import copy
import io
from pathlib import Path
from visitor_analytics import Analytics, EVENTS
import secrets

def flower():
    return '''<svg viewBox="0 0 160 170" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><g stroke="currentColor" stroke-width="1.3"><path d="M78 106c-3-27-31-23-41-40-9-18 11-20 9-36-2-17 22-8 32-21 12-13 17 13 30 12 20-2 12 18 26 27 15 13-9 21-7 36 2 18-31 12-49 22Z"/><path d="M79 104C52 65 52 37 70 20M81 104c-2-42 7-62 28-76M80 104c11-33 27-48 49-48M78 104C51 79 39 71 35 58M80 105c-5 30 13 38 4 60M84 147c20-1 24-13 26-20-16 0-25 7-26 20M83 137c-19-1-22-10-24-16 12-1 21 5 24 16"/><path d="m70 100 1-22m7 24 4-28m3 30 12-25m-9 26 18-16"/><circle cx="71" cy="77" r="2"/><circle cx="83" cy="72" r="2"/><circle cx="98" cy="77" r="2"/></g></svg>'''


def render_card(st,data,vcard,store=None,preview=False,catalog_override=None):
    import streamlit.components.v1 as components
    if not preview:
        st.markdown("""<style>
        .stApp{background:#fffdf9;color:#302722}
        header[data-testid="stHeader"]{display:none!important}
        [data-testid="stMain"]{overflow:hidden!important;height:100vh!important;height:100dvh!important}
        [data-testid="stMainBlockContainer"]{width:100%!important;max-width:none!important;padding:0!important;margin:0 auto!important;flex-shrink:0!important;height:100vh!important;height:100dvh!important}
        [data-testid="stVerticalBlock"]{gap:0!important}
        iframe[title*="naf_compact_card"]{border:0!important;display:block!important;width:100%!important;height:100vh!important;height:100dvh!important}
        </style>""",unsafe_allow_html=True)
    card=copy.deepcopy(data)
    from collection_store import CollectionStore
    if catalog_override is not None:
        card['collection'] = catalog_override
    else:
        storage = CollectionStore(store) if store else None
        try:
            if storage:
                catalog, _ = storage.load()
                card['collection'] = storage.public_catalog(catalog)
                st.session_state['last_public_collection'] = card['collection']
            else:
                import json
                from collection_store import validate_catalog
                card['collection'] = validate_catalog(json.loads((Path(__file__).parent/'data'/'collection.json').read_text('utf-8')))
        except (RuntimeError, ValueError, FileNotFoundError):
            if st.session_state.get('last_public_collection'):
                card['collection'] = st.session_state['last_public_collection']
            else:
                import json
                from collection_store import validate_catalog
                card['collection'] = validate_catalog(json.loads((Path(__file__).parent/'data'/'collection.json').read_text('utf-8')))
    if not card['logo']:
        for name in ['logo.png','assets/logo.png','Logo for web.png']:
            path=Path(__file__).parent/name
            if path.is_file():
                card['logo']='data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()
                break
    qr=''
    if card['public_url']:
        import qrcode
        output=io.BytesIO()
        qrcode.make(card['public_url']).save(output,format='PNG')
        qr='data:image/png;base64,'+base64.b64encode(output.getvalue()).decode()
    # Count once per public Streamlit session, not once per component rerun.
    # Keep a stable action ID so retries cannot double count a saved visit.
    if not preview and store and not st.session_state.get('admin_auth'):
        visit_id = st.session_state.setdefault('analytics_visit_id', secrets.token_hex(16))
        if not st.session_state.get('analytics_visit_saved'):
            st.session_state['analytics_visit_saved'] = Analytics(store).count('view', visit_id)
    component=components.declare_component('naf_compact_card',path=str(Path(__file__).parent/'frontend'))
    event=component(card=card,vcard=base64.b64encode(vcard(data)).decode(),qr=qr,flower=flower(),preview=preview,key='preview_card' if preview else 'public_card',default=None)
    if (not preview and store and not st.session_state.get('admin_auth')
            and isinstance(event, dict) and event.get('event') in EVENTS and event['event'] != 'view'):
        event_id=event.get('id')
        seen=st.session_state.setdefault('seen_card_events',[])
        if isinstance(event_id,str) and len(event_id) <= 160 and event_id not in seen:
            if Analytics(store).count(event['event'], event_id):
                seen.append(event_id)
                del seen[:-500]
            else:
                st.session_state['analytics_unavailable']=True

