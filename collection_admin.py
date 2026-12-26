"""Owner-only collection workflow; called only after the existing admin login."""
import base64
import copy
import uuid
from collection_store import CollectionStore, MAX_BATCH, MAX_ITEMS, prepare_photo, new_photo_path, sizes_list, validate_catalog


def reset_draft(st):
    for key in ('collection_draft', 'collection_sha', 'collection_uploads', 'collection_baseline'):
        st.session_state.pop(key, None)
    st.session_state.collection_editor_version = st.session_state.get('collection_editor_version', 0) + 1


def changed(st, notice):
    st.session_state.collection_editor_version = st.session_state.get('collection_editor_version', 0) + 1
    st.session_state.collection_notice = notice
    st.rerun()


def image_preview(st, storage, item, uploads, width=180):
    if item['src'] in uploads:
        st.image(uploads[item['src']], width=width)
    else:
        local = storage.root / 'frontend' / item['src']
        st.image(str(local) if local.is_file() else storage.photo_url(item['src']), width=width)


def navigate(st, page):
    st.session_state.collection_workspace = page


def stock_totals(items):
    known = [p for p in items if p.get('stockOnHand') is not None]
    return sum(p['stockOnHand'] for p in known), len(known), sum(0 < p['stockOnHand'] <= 5 for p in known)


def collection_manager(st, card_store):
    from admin_theme import STYLE, header
    st.markdown(STYLE, unsafe_allow_html=True)
    storage = CollectionStore(card_store)
    if not storage.ready:
        st.info('Connect the existing GitHub storage in Streamlit Secrets to enable publishing.')
        return
    if 'collection_draft' not in st.session_state:
        try:
            catalog, sha = storage.load()
        except (RuntimeError, ValueError, FileNotFoundError) as error:
            st.error(str(error)); return
        st.session_state.collection_draft = catalog
        st.session_state.collection_baseline = copy.deepcopy(catalog)
        st.session_state.collection_sha = sha
        st.session_state.collection_uploads = {}
    draft, uploads = st.session_state.collection_draft, st.session_state.collection_uploads
    version = st.session_state.get('collection_editor_version', 0)
    pending = draft != st.session_state.collection_baseline
    names = {c['id']: c['name'] for c in draft['categories']}; categories = list(names)
    with st.sidebar:
        st.markdown('<div class="naf-studio-brand"><strong>NAF by Nafees</strong><span>Collection studio</span></div>', unsafe_allow_html=True)
        page = st.radio('Workspace', ['Overview','Inventory','Add products','Categories','Preview & publish'],key='collection_workspace',label_visibility='collapsed')
        st.divider()
        st.caption(f"{len(draft['items'])} products / {len(categories)} categories")
        st.caption('Draft changes waiting to publish' if pending else 'Your collection is up to date')
        st.link_button('View business card','https://naf-business-card.streamlit.app/',use_container_width=True)
        st.link_button('Business settings','?page=admin',use_container_width=True)
        if st.button('Sign out',key='collection_sign_out',use_container_width=True):
            st.session_state.clear(); st.rerun()
    descriptions = {
        'Overview':'Your collection, inventory and publishing activity in one place.',
        'Inventory':'Search your products, select an item and keep its stock and details current.',
        'Add products':'Upload a single piece or a batch and prepare it for your collection.',
        'Categories':'Organize your collection and welcome visitors to every category.',
        'Preview & publish':'Review your changes and choose when they go live.'}
    header(st,page,descriptions[page],pending)
    if st.session_state.get('collection_notice'): st.success(st.session_state.pop('collection_notice'))
    st.write('')
    units, known, low = stock_totals(draft['items'])
    cols=st.columns(4)
    cols[0].metric('Total products',len(draft['items']))
    cols[1].metric('Units on hand',units,help=f'Counts entered for {known} of {len(draft["items"])} products. Blank quantities are not included.')
    cols[2].metric('Low stock',low,help='Products with 1 to 5 sellable units remaining.')
    cols[3].metric('Out of stock',sum(not p['inStock'] for p in draft['items']))
    st.write('')
    if page=='Overview': overview_workspace(st,storage,draft,uploads,names,pending)
    elif page=='Inventory': inventory_workspace(st,storage,draft,uploads,version,names,categories)
    elif page=='Add products': add_workspace(st,storage,draft,uploads,version,names,categories)
    elif page=='Categories': category_workspace(st,storage,card_store,draft,uploads,version,names,categories,pending)
    else: publish_workspace(st,storage,card_store,draft,uploads,version,names,categories,pending)


def overview_workspace(st,storage,draft,uploads,names,pending):
    from admin_theme import summary
    left,right=st.columns([2,1],gap='large')
    with left:
        with st.container(border=True):
            st.subheader('Your collection at a glance')
            for category,name in names.items():
                items=[p for p in draft['items'] if p['category']==category]
                st.progress(len(items)/max(1,len(draft['items'])),text=f'{name} / {len(items)} products')
            st.button('Manage inventory',on_click=navigate,args=(st,'Inventory'),use_container_width=True)
        st.subheader('Recently added')
        recent=list(reversed(draft['items']))[:6]
        for offset in range(0,len(recent),3):
            for column,item in zip(st.columns(3),recent[offset:offset+3]):
                with column,st.container(border=True):
                    image_preview(st,storage,item,uploads,width=150)
                    st.markdown('**'+item['name'].replace('*','')+'**')
                    qty=item.get('stockOnHand')
                    st.caption(names[item['category']])
                    st.caption(('In stock' if item['inStock'] else 'Out of stock')+(f' / {qty} on hand' if qty is not None else ' / quantity not set'))
    with right:
        with st.container(border=True):
            st.subheader('Publishing')
            summary(st,[('Status','Draft changes' if pending else 'Published'),('Visible products',sum(p['visible'] for p in draft['items'])),('Hidden products',sum(not p['visible'] for p in draft['items'])),('New photos waiting',len({p['src'] for p in draft['items']} & set(uploads)))])
            st.button('Review & publish',type='primary',on_click=navigate,args=(st,'Preview & publish'),use_container_width=True)
        with st.container(border=True):
            st.subheader('Quick actions')
            st.button('Add product photos',on_click=navigate,args=(st,'Add products'),use_container_width=True)
            st.button('Organize categories',on_click=navigate,args=(st,'Categories'),use_container_width=True)
        with st.container(border=True):
            st.subheader('Inventory reminder')
            unknown=sum(p.get('stockOnHand') is None for p in draft['items'])
            st.write(f'{unknown} products still need a stock count.' if unknown else 'All your products have a stock count.')
            st.caption('Count sellable sets or pairs. Update counts after sales; Etsy and Instagram orders do not deduct stock automatically.')


def add_workspace(st,storage,draft,uploads,version,names,categories):
    st.caption('Add up to 20 new or replacement photos per publish. Batch details apply to every photo; edit individual items afterward.')
    with st.form(f'collection_add_{version}'):
        left,right=st.columns([2,1],gap='large')
        with left:
            st.subheader('Product information')
            title=st.text_input('Item name (optional for a batch)',max_chars=100,placeholder='Give your new pieces a name')
            category=st.selectbox('Category',categories,format_func=names.get,key=f'add_category_{version}')
            a,b=st.columns(2)
            material=a.text_input('Material',max_chars=160,placeholder='Glass, metal, gold-plated alloy')
            sizes=b.text_input('Available sizes (separate with commas)',placeholder='2.4, 2.6, 2.8')
            details=st.text_area('Extra details (optional)',max_chars=500)
            st.subheader('Product photos')
            photos=st.file_uploader('Choose product photos',type=['jpg','jpeg','png','webp'],accept_multiple_files=True,key=f'collection_new_photos_{version}')
        with right:
            st.subheader('Inventory & visibility')
            quantity=st.number_input('Stock on hand (optional)',min_value=0,max_value=999999,value=None,step=1,help='Sellable sets or pairs per photo. Leave blank if you have not counted yet.')
            in_stock=st.checkbox('In stock',value=True,help='Used only when stock on hand is blank. A count of zero automatically means out of stock.')
            visible=st.checkbox('Show on business card',value=True)
            st.caption('A known stock count controls availability automatically. Exact counts are not shown on the business card.')
        submit=st.form_submit_button('Add photos to draft',type='primary',use_container_width=True)
    if submit:
        try:
            if not photos: raise ValueError('Choose at least one photo.')
            if len(photos)>MAX_BATCH or len(draft['items'])+len(photos)>MAX_ITEMS: raise ValueError('Add up to 20 photos at a time, with up to 400 in the collection.')
            used={p['src'] for p in draft['items']}
            if len([p for p in uploads if p in used])+len(photos)>MAX_BATCH: raise ValueError('Publish your current new photos before adding more than 20.')
            staged_items,staged_uploads=[],{}
            parsed_sizes=sizes_list(sizes); count=sum(p['category']==category for p in draft['items'])
            with st.spinner('Preparing your photos...'):
                for i,photo in enumerate(photos,1):
                    src=new_photo_path(); staged_uploads[src]=prepare_photo(photo)
                    name=(title.strip()+(f' {i}' if len(photos)>1 else '')) if title.strip() else f'{names[category]} {count+i}'
                    staged_items.append({'id':uuid.uuid4().hex,'category':category,'name':name,'alt':name,'src':src,'inStock':in_stock,'stockOnHand':int(quantity) if quantity is not None else None,'visible':visible,'material':material,'sizes':parsed_sizes,'details':details})
            candidate=copy.deepcopy(draft); candidate['items'].extend(staged_items)
            st.session_state.collection_draft=validate_catalog(candidate); uploads.update(staged_uploads)
        except (ValueError,OSError) as error: st.error(str(error))
        else: changed(st,f'{len(staged_items)} photo(s) added to your draft. Publish when you are ready.')


def inventory_workspace(st,storage,draft,uploads,version,names,categories):
    with st.container(border=True):
        a,b,c=st.columns([2,1,1])
        search=a.text_input('Search products',placeholder='Search name, material or size',key='inventory_search')
        category_filter=b.selectbox('Browse category',['all']+categories,format_func=lambda k:'All categories' if k=='all' else names[k],key='collection_filter')
        status=c.selectbox('Stock filter',['All stock','In stock','Out of stock','Low stock','Quantity not set','Hidden'],key='inventory_status')
        choices=[]
        for p in draft['items']:
            qty=p.get('stockOnHand')
            if category_filter!='all' and p['category']!=category_filter: continue
            if search.strip().casefold() not in ' '.join([p['name'],p['material'],*p['sizes']]).casefold(): continue
            if status=='In stock' and not p['inStock'] or status=='Out of stock' and p['inStock']: continue
            if status=='Low stock' and not (qty is not None and 0<qty<=5): continue
            if status=='Quantity not set' and qty is not None or status=='Hidden' and p['visible']: continue
            choices.append(p)
        st.caption(f"{len(choices)} of {len(draft['items'])} products / select a row to edit below")
        if not choices: st.info('No products match these filters.'); return
        rows=[{'Photo':storage.photo_url(p['src']) if p['src'] not in uploads else 'data:image/jpeg;base64,'+base64.b64encode(uploads[p['src']]).decode(),'Product':p['name'],'Category':names[p['category']],'On hand':p.get('stockOnHand'),'Availability':'In stock' if p['inStock'] else 'Out of stock','Visibility':'Published' if p['visible'] else 'Hidden'} for p in choices]
        table_key=f'inventory_table_{version}_{category_filter}_{status}_{search}'
        table=st.dataframe(rows,hide_index=True,use_container_width=True,height=min(440,48+len(rows)*40),column_config={'Photo':st.column_config.ImageColumn('Photo',width='small'),'On hand':st.column_config.NumberColumn('On hand',format='%d')},on_select='rerun',selection_mode='single-row',key=table_key)
    lookup={p['id']:p for p in choices}; select_key=f'collection_selected_{version}_{category_filter}_{status}_{search}'
    selected_rows=table.selection.rows
    if selected_rows:
        row_id=choices[selected_rows[0]]['id']
        if st.session_state.get('inventory_last_row')!=(table_key,row_id):
            st.session_state[select_key]=row_id; st.session_state.inventory_last_row=(table_key,row_id)
    selected=st.selectbox('Choose an item',list(lookup),format_func=lambda k:lookup[k]['name'],key=select_key)
    item=lookup[selected]
    st.subheader('Edit product')
    with st.form(f'collection_edit_{version}_{selected}'):
        left,right=st.columns([2,1],gap='large')
        with left:
            item_name=st.text_input('Item name',item['name'],max_chars=120)
            item_category=st.selectbox('Category',categories,index=categories.index(item['category']),format_func=names.get)
            a,b=st.columns(2)
            item_material=a.text_input('Material',item['material'],max_chars=160)
            item_sizes=b.text_input('Available sizes (separate with commas)',', '.join(item['sizes']))
            item_details=st.text_area('Extra details (optional)',item['details'],max_chars=500)
            with st.expander('Photo & display settings'):
                item_alt=st.text_input('Photo description (for accessibility)',item['alt'],max_chars=180)
                position=st.number_input('Display position in collection',min_value=1,max_value=len(draft['items']),value=next(i for i,p in enumerate(draft['items'],1) if p['id']==selected),step=1)
                replacement=st.file_uploader('Replace photo (optional)',type=['jpg','jpeg','png','webp'],key=f'replace_{version}_{selected}')
        with right:
            image_preview(st,storage,item,uploads,width=190)
            st.subheader('Inventory')
            quantity=st.number_input('Stock on hand (optional)',min_value=0,max_value=999999,value=item.get('stockOnHand'),step=1,help='Count sellable sets or pairs, not individual bangles. Leave blank for manual availability.')
            item_stock=st.checkbox('In stock',item['inStock'],help='When a count is entered, zero means out of stock and a positive number means in stock.')
            item_visible=st.checkbox('Show on business card',item['visible'])
            st.caption('Counts are not displayed on the business card. Update after each sale; orders are not deducted automatically.')
            remove=st.checkbox('Remove this item from the collection',help='Applied only when you publish.')
        save_item=st.form_submit_button('Save item to draft',type='primary',use_container_width=True)
    if save_item:
        try:
            candidate=copy.deepcopy(draft); candidate['items']=[p for p in candidate['items'] if p['id']!=selected]; staged={}
            if not remove:
                updated=dict(item,name=item_name,category=item_category,material=item_material,sizes=sizes_list(item_sizes),details=item_details,alt=item_alt,inStock=item_stock,stockOnHand=int(quantity) if quantity is not None else None,visible=item_visible)
                if replacement:
                    used={p['src'] for p in candidate['items']}
                    if len([p for p in uploads if p in used])>=MAX_BATCH: raise ValueError('Publish your current uploads before replacing more photos.')
                    updated['src']=new_photo_path(); staged[updated['src']]=prepare_photo(replacement)
                candidate['items'].insert(int(position)-1,updated)
            st.session_state.collection_draft=validate_catalog(candidate); uploads.update(staged)
        except (ValueError,OSError) as error: st.error(str(error))
        else: changed(st,'Product updated in your draft. Publish to update the business card.')


def category_workspace(st, storage, card_store, draft, uploads, version, names, categories, pending):
    st.subheader('Your collection categories')
    category_id = st.selectbox('Choose category to edit', categories, format_func=names.get, key=f'category_edit_{version}')
    existing = next(c for c in draft['categories'] if c['id'] == category_id)
    with st.form(f'category_update_{version}_{category_id}'):
        label = st.text_input('Category name', existing['name'], max_chars=40)
        message = st.text_area('Welcome message when this category has no photos', existing['message'], max_chars=300)
        update_category = st.form_submit_button('Save category to draft')
    if update_category:
        candidate = copy.deepcopy(draft)
        for category in candidate['categories']:
            if category['id'] == category_id:
                category.update(name=label, message=message)
        try:
            st.session_state.collection_draft = validate_catalog(candidate)
        except ValueError as error:
            st.error(str(error))
        else:
            changed(st, 'Category updated in your draft.')
    with st.form(f'category_add_{version}'):
        new_name = st.text_input('New category name', max_chars=40, placeholder='For example: Hair Accessories')
        new_message = st.text_input('Welcome message (optional)', max_chars=300)
        create_category = st.form_submit_button('Add category to draft')
    if create_category:
        candidate = copy.deepcopy(draft)
        candidate['categories'].append({'id': 'category-' + uuid.uuid4().hex[:12], 'name': new_name, 'message': new_message})
        try:
            st.session_state.collection_draft = validate_catalog(candidate)
        except ValueError as error:
            st.error(str(error))
        else:
            changed(st, 'New category added to your draft.')



def publish_workspace(st, storage, card_store, draft, uploads, version, names, categories, pending):
    st.subheader('Ready to show your collection?')
    st.write('Review your draft, then publish it. Visitors see your changes when they open or refresh the business card. The home photo strip uses your visible items too.')
    with st.expander('Preview the business card with this draft'):
        if st.checkbox('Show draft preview', key=f'collection_preview_{version}'):
            try:
                data, _ = card_store.load()
                from app import vcard
                from card_design import render_card
                render_card(st, data, vcard, preview=True, catalog_override=storage.public_catalog(draft, uploads))
            except (RuntimeError, ValueError, FileNotFoundError) as error:
                st.error(str(error))
    if st.button('Publish collection', type='primary', disabled=not pending, key='publish_collection'):
        try:
            with st.spinner('Publishing your collection...'):
                storage.save(draft, st.session_state.collection_sha, uploads)
        except (RuntimeError, ValueError, FileNotFoundError) as error:
            st.error(str(error))
        else:
            reset_draft(st)
            st.session_state.collection_notice = 'Published! Open or refresh your business card to see the changes.'
            st.rerun()
    if st.button('Check publish status'):
        try:
            current, sha = storage.load()
            if current == validate_catalog(draft):
                st.session_state.collection_sha = sha
                st.session_state.collection_baseline = copy.deepcopy(current)
                st.session_state.collection_uploads = {}
                st.success('This exact collection is published.')
            else:
                st.info('Your draft is different from the published collection. It is still safe here in this session.')
        except (RuntimeError, ValueError, FileNotFoundError) as error:
            st.error(str(error))
    discard = st.checkbox('Discard my unpublished collection changes and reload', key='collection_confirm_discard')
    if st.button('Reload published collection', disabled=not discard):
        reset_draft(st)
        st.rerun()
    st.caption('Keep this session open until you publish. Unpublished drafts are not saved if the server session ends.')
