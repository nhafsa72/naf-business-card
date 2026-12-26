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


def collection_manager(st, card_store):
    st.header('Collection Manager')
    st.caption('Upload your photos, add the helpful details, then publish. Your business card uses this same collection.')
    storage = CollectionStore(card_store)
    if not storage.ready:
        st.info('Connect the existing GitHub storage in Streamlit Secrets to enable publishing. Use the same repository and token as the card editor.')
        return
    if 'collection_draft' not in st.session_state:
        try:
            catalog, sha = storage.load()
        except (RuntimeError, ValueError, FileNotFoundError) as error:
            st.error(str(error))
            return
        st.session_state.collection_draft = catalog
        st.session_state.collection_baseline = copy.deepcopy(catalog)
        st.session_state.collection_sha = sha
        st.session_state.collection_uploads = {}
    draft = st.session_state.collection_draft
    uploads = st.session_state.collection_uploads
    version = st.session_state.get('collection_editor_version', 0)
    if st.session_state.get('collection_notice'):
        st.success(st.session_state.pop('collection_notice'))
    pending = draft != st.session_state.collection_baseline
    st.info('You have unpublished changes.' if pending else 'You are viewing the published collection. Changes stay in your draft until you publish.')
    a, b, c = st.columns(3)
    a.metric('Photos', len(draft['items']))
    b.metric('In stock', sum(p['visible'] and p['inStock'] for p in draft['items']))
    c.metric('Categories', len(draft['categories']))
    names = {c['id']: c['name'] for c in draft['categories']}
    categories = list(names)
    add, edit, groups, publish = st.tabs(['Add photos', 'Edit items', 'Categories', 'Preview & publish'])

    with add:
        st.subheader('Add to your collection')
        st.caption('Add up to 20 photos per publish. For a batch, these details apply to every photo; you can adjust each one in Edit items.')
        with st.form(f'collection_add_{version}'):
            category = st.selectbox('Category', categories, format_func=names.get, key=f'add_category_{version}')
            title = st.text_input('Item name (optional for a batch)', max_chars=100, help='Leave blank to number photos within the category.')
            material = st.text_input('Material', max_chars=160, placeholder='For example: Metal, glass, gold-plated alloy')
            sizes = st.text_input('Available sizes (separate with commas)', placeholder='2.4, 2.6, 2.8')
            details = st.text_area('Extra details (optional)', max_chars=500)
            in_stock = st.checkbox('In stock', value=True)
            visible = st.checkbox('Show on business card', value=True)
            photos = st.file_uploader('Choose product photos', type=['jpg', 'jpeg', 'png', 'webp'], accept_multiple_files=True, key=f'collection_new_photos_{version}')
            submit = st.form_submit_button('Add photos to draft', type='primary')
        if submit:
            try:
                if not photos:
                    raise ValueError('Choose at least one photo.')
                if len(photos) > MAX_BATCH or len(draft['items']) + len(photos) > MAX_ITEMS:
                    raise ValueError('Add up to 20 photos at a time, with up to 400 in the collection.')
                used = {p['src'] for p in draft['items']}
                if len([p for p in uploads if p in used]) + len(photos) > MAX_BATCH:
                    raise ValueError('Publish your current new photos before adding more than 20.')
                parsed_sizes = sizes_list(sizes)
                staged_items, staged_uploads = [], {}
                count = sum(p['category'] == category for p in draft['items'])
                with st.spinner('Preparing your photos...'):
                    for i, photo in enumerate(photos, 1):
                        src = new_photo_path()
                        staged_uploads[src] = prepare_photo(photo)
                        name = (title.strip() + (f' {i}' if len(photos) > 1 else '')) if title.strip() else f'{names[category]} {count+i}'
                        staged_items.append({'id': uuid.uuid4().hex, 'category': category, 'name': name, 'alt': name, 'src': src,
                            'inStock': in_stock, 'visible': visible, 'material': material, 'sizes': parsed_sizes, 'details': details})
                candidate = copy.deepcopy(draft)
                candidate['items'].extend(staged_items)
                st.session_state.collection_draft = validate_catalog(candidate)
                uploads.update(staged_uploads)
            except (ValueError, OSError) as error:
                st.error(str(error))
            else:
                changed(st, f'{len(staged_items)} photo(s) added to your draft. Publish when you are ready.')

    with edit:
        st.subheader('Update a photo and its details')
        category_filter = st.selectbox('Browse category', ['all'] + categories, format_func=lambda k: 'All categories' if k == 'all' else names[k], key='collection_filter')
        choices = [p for p in draft['items'] if category_filter == 'all' or p['category'] == category_filter]
        if not choices:
            st.info('No photos here yet. Use Add photos to start this category.')
        else:
            lookup = {p['id']: p for p in choices}
            selected = st.selectbox('Choose an item', list(lookup), format_func=lambda k: lookup[k]['name'] + ' � ' + names[lookup[k]['category']] + (' � hidden' if not lookup[k]['visible'] else ''), key=f'collection_selected_{version}_{category_filter}')
            item = lookup[selected]
            image_preview(st, storage, item, uploads)
            with st.form(f'collection_edit_{version}_{selected}'):
                item_name = st.text_input('Item name', item['name'], max_chars=120)
                item_category = st.selectbox('Category', categories, index=categories.index(item['category']), format_func=names.get)
                item_material = st.text_input('Material', item['material'], max_chars=160)
                item_sizes = st.text_input('Available sizes (separate with commas)', ', '.join(item['sizes']), help='These are labels, so 2.4 stays 2.4. You can also enter One size or Adjustable.')
                item_details = st.text_area('Extra details (optional)', item['details'], max_chars=500)
                item_alt = st.text_input('Photo description (for accessibility)', item['alt'], max_chars=180)
                item_stock = st.checkbox('In stock', item['inStock'])
                item_visible = st.checkbox('Show on business card', item['visible'])
                position = st.number_input('Display position in collection', min_value=1, max_value=len(draft['items']), value=next(i for i, p in enumerate(draft['items'], 1) if p['id'] == selected), step=1)
                replacement = st.file_uploader('Replace photo (optional)', type=['jpg', 'jpeg', 'png', 'webp'], key=f'replace_{version}_{selected}')
                remove = st.checkbox('Remove this item from the collection', help='This takes effect only when you publish. Discard your draft to undo it.')
                save_item = st.form_submit_button('Save item to draft', type='primary')
            if save_item:
                try:
                    candidate = copy.deepcopy(draft)
                    candidate['items'] = [p for p in candidate['items'] if p['id'] != selected]
                    staged = {}
                    if not remove:
                        updated = dict(item, name=item_name, category=item_category, material=item_material, sizes=sizes_list(item_sizes), details=item_details, alt=item_alt, inStock=item_stock, visible=item_visible)
                        if replacement:
                            used = {p['src'] for p in candidate['items']}
                            if len([p for p in uploads if p in used]) >= MAX_BATCH:
                                raise ValueError('Publish your current uploads before replacing more photos.')
                            updated['src'] = new_photo_path()
                            staged[updated['src']] = prepare_photo(replacement)
                        candidate['items'].insert(int(position)-1, updated)
                    st.session_state.collection_draft = validate_catalog(candidate)
                    uploads.update(staged)
                except (ValueError, OSError) as error:
                    st.error(str(error))
                else:
                    changed(st, 'Item updated in your draft. Publish to update the business card.')

    with groups:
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

    with publish:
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
        st.link_button('Open business card', 'https://naf-business-card.streamlit.app/')
