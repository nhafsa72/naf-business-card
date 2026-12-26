"""Validated public catalog and atomic, durable GitHub collection publishing."""
import base64
import copy
import io
import json
import re
import uuid
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

CATALOG_PATH = 'data/collection.json'
MAX_ITEMS = 400
MAX_BATCH = 20


def plain(value, limit, label):
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError(f'{label} must be plain text, up to {limit} characters.')
    return value.strip()


def sizes_list(value):
    if isinstance(value, str):
        value = [part.strip() for part in value.split(',') if part.strip()]
    if not isinstance(value, list) or len(value) > 30:
        raise ValueError('Use up to 30 sizes, separated by commas.')
    return list(dict.fromkeys(plain(size, 40, 'Each size') for size in value if size))


def validate_catalog(data):
    if not isinstance(data, dict) or data.get('version') != 1:
        raise ValueError('This collection format is not supported.')
    categories, items = data.get('categories'), data.get('items')
    if not isinstance(categories, list) or not 1 <= len(categories) <= 12:
        raise ValueError('Keep between one and twelve collection categories.')
    clean_categories, ids = [], set()
    for category in categories:
        if not isinstance(category, dict):
            raise ValueError('Invalid category.')
        key = plain(category.get('id', ''), 60, 'Category ID')
        name = plain(category.get('name', ''), 40, 'Category name')
        if not re.fullmatch(r'[a-z][a-z0-9-]{0,59}', key) or key in ids or not name:
            raise ValueError('Categories need unique IDs and a name.')
        ids.add(key)
        clean_categories.append({'id': key, 'name': name,
            'message': plain(category.get('message', ''), 300, 'Welcome message')})
    if not isinstance(items, list) or len(items) > MAX_ITEMS:
        raise ValueError(f'Use up to {MAX_ITEMS} collection photos.')
    clean_items, item_ids = [], set()
    for item in items:
        if not isinstance(item, dict):
            raise ValueError('Invalid collection item.')
        key = plain(item.get('id', ''), 80, 'Item ID')
        if not re.fullmatch(r'[a-zA-Z0-9-]{1,80}', key) or key in item_ids:
            raise ValueError('Each item needs a unique ID.')
        item_ids.add(key)
        category = item.get('category')
        if category not in ids:
            raise ValueError('Choose an existing category for every item.')
        src = plain(item.get('src', ''), 220, 'Photo path')
        if not re.fullmatch(r'collection/[a-z0-9-]+/[a-zA-Z0-9-]+\.jpg', src):
            raise ValueError('Use the photo uploader to add collection images.')
        name = plain(item.get('name', ''), 120, 'Item name')
        if not name:
            raise ValueError('Every photo needs an item name.')
        for flag in ('inStock', 'visible'):
            if type(item.get(flag)) is not bool:
                raise ValueError('Choose valid stock and visibility settings.')
        quantity = item.get('stockOnHand')
        if quantity is not None and (type(quantity) is not int or not 0 <= quantity <= 999999):
            raise ValueError('Stock on hand must be a whole number from 0 to 999999, or left blank.')
        clean_items.append({'id': key, 'category': category, 'name': name,
            'src': src, 'alt': plain(item.get('alt', name), 180, 'Photo description'),
            'inStock': quantity > 0 if quantity is not None else item['inStock'], 'visible': item['visible'],
            'stockOnHand': quantity,
            'material': plain(item.get('material', ''), 160, 'Material'),
            'sizes': sizes_list(item.get('sizes', [])),
            'details': plain(item.get('details', ''), 500, 'Extra details')})
    result = {'version': 1, 'categories': clean_categories, 'items': clean_items}
    if len(encode_catalog(result)) > 800_000:
        raise ValueError('The collection information is too large. Please shorten item details.')
    return result


def encode_catalog(data):
    return (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8')


def prepare_photo(upload):
    """Decode rather than trusting a filename, and strip metadata on re-encoding."""
    from PIL import Image, ImageOps, UnidentifiedImageError
    raw = upload.getvalue()
    if not raw or len(raw) > 10 * 1024 * 1024:
        raise ValueError('Choose a photo under 10 MB.')
    try:
        with Image.open(io.BytesIO(raw)) as source:
            if source.format not in ('JPEG', 'PNG', 'WEBP'):
                raise ValueError('Choose a JPG, PNG or WebP photo.')
            if source.width * source.height > 25_000_000:
                raise ValueError('Choose a photo under 25 megapixels.')
            image = ImageOps.exif_transpose(source).convert('RGB')
            image.thumbnail((1200, 1200), Image.Resampling.LANCZOS)
            for quality in (88, 78, 65):
                output = io.BytesIO()
                image.save(output, 'JPEG', quality=quality, optimize=True)
                if len(output.getvalue()) <= 300_000:
                    return output.getvalue()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError):
        raise ValueError('This photo could not be opened. Please choose another image.') from None
    raise ValueError('Please use a smaller or simpler photo.')


def new_photo_path():
    return 'collection/uploads/' + uuid.uuid4().hex + '.jpg'


class CollectionStore:
    def __init__(self, card_store):
        self.repo, self.token, self.branch = card_store.repo, card_store.token, card_store.branch
        self.ready = card_store.ready
        self.root = Path(__file__).parent

    def request(self, method, path, body=None):
        endpoint = 'https://api.github.com/repos/' + self.repo + '/' + path
        headers = {'Accept': 'application/vnd.github+json', 'Authorization': 'Bearer ' + self.token,
            'User-Agent': 'NAF-collection-manager', 'X-GitHub-Api-Version': '2022-11-28'}
        if body is not None:
            headers['Content-Type'] = 'application/json'
        try:
            with urlopen(Request(endpoint, method=method, headers=headers,
                    data=json.dumps(body).encode() if body is not None else None), timeout=30) as response:
                return json.load(response)
        except HTTPError as error:
            if error.code == 404:
                raise FileNotFoundError('The collection or repository could not be found.') from None
            if error.code in (409, 422):
                raise RuntimeError('The website changed while publishing. Your draft is still here. Reload the saved collection before trying again.') from None
            raise RuntimeError(f'Publishing service returned {error.code}. Check the existing GitHub connection and try again.') from None
        except (URLError, TimeoutError, OSError):
            raise RuntimeError('The connection stopped before publishing was confirmed. Your draft is still here.') from None

    def load(self, ref=None):
        if not self.ready:
            return validate_catalog(json.loads((self.root / CATALOG_PATH).read_text('utf-8'))), None
        response = self.request('GET', 'contents/' + CATALOG_PATH + '?ref=' + quote(ref or self.branch, safe=''))
        try:
            raw = base64.b64decode(response['content'], validate=False)
            return validate_catalog(json.loads(raw)), response['sha']
        except (ValueError, KeyError):
            raise ValueError('The saved collection could not be read. Your current draft has not been published.') from None

    def photo_url(self, src):
        return 'https://raw.githubusercontent.com/' + self.repo + '/' + quote(self.branch, safe='') + '/frontend/' + src

    def public_catalog(self, catalog, uploads=None):
        public = copy.deepcopy(validate_catalog(catalog))
        public['items'] = [p for p in public['items'] if p['visible']]
        for photo in public['items']:
            photo.pop('stockOnHand', None)
            if uploads and photo['src'] in uploads:
                photo['src'] = 'data:image/jpeg;base64,' + base64.b64encode(uploads[photo['src']]).decode()
            elif self.ready and photo['src'].startswith('collection/uploads/'):
                photo['src'] = self.photo_url(photo['src'])
        return public

    def save(self, catalog, expected_sha, uploads):
        if not self.ready or not expected_sha:
            raise RuntimeError('The existing GitHub storage connection must be configured before publishing.')
        clean = validate_catalog(catalog)
        used = {p['src'] for p in clean['items']}
        pending = {path: raw for path, raw in uploads.items() if path in used}
        if len(pending) > MAX_BATCH:
            raise ValueError(f'Publish at most {MAX_BATCH} new or replaced photos at a time.')
        for path, raw in pending.items():
            if not re.fullmatch(r'collection/uploads/[a-f0-9]{32}\.jpg', path) or not isinstance(raw, bytes) or len(raw) > 300_000 or not raw.startswith(b'\xff\xd8'):
                raise ValueError('A pending photo is invalid. Add that photo again.')
        head = self.request('GET', 'git/ref/heads/' + quote(self.branch, safe=''))['object']['sha']
        _, actual_sha = self.load(ref=head)
        if actual_sha != expected_sha:
            raise RuntimeError('Someone published a newer collection. Your draft has not overwritten it. Reload the saved collection and apply your edits again.')
        commit = self.request('GET', 'git/commits/' + head)
        entries = []
        for path, raw in pending.items():
            blob = self.request('POST', 'git/blobs', {'encoding': 'base64', 'content': base64.b64encode(raw).decode()})
            entries.append({'path': 'frontend/' + path, 'mode': '100644', 'type': 'blob', 'sha': blob['sha']})
        blob = self.request('POST', 'git/blobs', {'encoding': 'base64', 'content': base64.b64encode(encode_catalog(clean)).decode()})
        entries.append({'path': CATALOG_PATH, 'mode': '100644', 'type': 'blob', 'sha': blob['sha']})
        tree = self.request('POST', 'git/trees', {'base_tree': commit['tree']['sha'], 'tree': entries})
        saved = self.request('POST', 'git/commits', {'message': 'Publish collection from NAF Collection Manager', 'tree': tree['sha'], 'parents': [head]})
        try:
            # Never force: a concurrent branch update must reject this commit.
            self.request('PATCH', 'git/refs/heads/' + quote(self.branch, safe=''), {'sha': saved['sha'], 'force': False})
        except RuntimeError:
            # A timed-out response may still have published successfully; reconcile once.
            try:
                latest, sha = self.load()
            except (RuntimeError, ValueError, FileNotFoundError):
                raise RuntimeError('Publishing could not be confirmed. Keep your draft and use Check publish status before trying again.') from None
            if latest == clean:
                return sha
            raise
        return blob['sha']

