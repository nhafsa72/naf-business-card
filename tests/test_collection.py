import base64
import copy
import io
import json
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from collection_store import CollectionStore, validate_catalog, sizes_list, prepare_photo, encode_catalog

ROOT = Path(__file__).resolve().parents[1]


class CollectionTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads((ROOT/'data/collection.json').read_text('utf-8'))
        self.store = CollectionStore(SimpleNamespace(repo='owner/repo', token='test-token', branch='main', ready=True))

    def test_migration_keeps_all_photos_without_inventing_details(self):
        clean = validate_catalog(self.catalog)
        self.assertEqual(len(clean['items']), 42)
        self.assertEqual(sum(p['category']=='jhumkas' for p in clean['items']), 29)
        self.assertEqual(sum(p['category']=='chooriyan' for p in clean['items']), 13)
        self.assertTrue(all(p['inStock'] and p['visible'] for p in clean['items']))
        self.assertEqual([(p['material'],p['sizes']) for p in clean['items']], [(p['material'],p['sizes']) for p in self.catalog['items']])

    def test_sizes_remain_labels_not_decimals(self):
        self.assertEqual(sizes_list('2.4, 2.6, 2.8, 2.4'), ['2.4', '2.6', '2.8'])
        self.assertEqual(sizes_list('One size, Adjustable'), ['One size', 'Adjustable'])

    def test_quantities_drive_stock_without_inventing_legacy_counts(self):
        clean = validate_catalog(self.catalog)
        self.assertTrue(all(p['stockOnHand'] is None for p in clean['items']))
        self.catalog['items'][0]['stockOnHand'] = 0
        self.catalog['items'][1]['stockOnHand'] = 7
        self.catalog['items'][1]['inStock'] = False
        clean = validate_catalog(self.catalog)
        self.assertFalse(clean['items'][0]['inStock'])
        self.assertTrue(clean['items'][1]['inStock'])
        self.assertEqual(clean['items'][1]['stockOnHand'], 7)
        public = self.store.public_catalog(self.catalog)
        self.assertFalse(any('stockOnHand' in p for p in public['items']))
        for count in (-1, 1.5, True, '4', 1000000):
            self.catalog['items'][0]['stockOnHand'] = count
            with self.subTest(count=count), self.assertRaises(ValueError):
                validate_catalog(self.catalog)

    def test_validation_rejects_paths_duplicate_ids_and_invalid_fields(self):
        for key, value in [('src','../../secrets.toml'), ('src','https://example.com/photo.jpg'), ('inStock','false'), ('category','missing'), ('material','x'*161)]:
            data = copy.deepcopy(self.catalog);data['items'][0][key]=value
            with self.subTest(key=key, value=str(value)[:20]), self.assertRaises(ValueError):
                validate_catalog(data)
        data=copy.deepcopy(self.catalog);data['items'].append(data['items'][0])
        with self.assertRaises(ValueError):validate_catalog(data)

    def test_hidden_items_not_sent_to_public_and_upload_urls_are_generated(self):
        self.catalog['items'][0]['visible']=False
        self.catalog['items'][1]['src']='collection/uploads/'+'a'*32+'.jpg'
        public=self.store.public_catalog(self.catalog)
        self.assertEqual(len(public['items']),41)
        self.assertTrue(public['items'][0]['src'].startswith('https://raw.githubusercontent.com/owner/repo/main/frontend/collection/uploads/'))
        preview=self.store.public_catalog(self.catalog, {self.catalog['items'][1]['src']: b'preview'})
        self.assertEqual(preview['items'][0]['src'],'data:image/jpeg;base64,cHJldmlldw==')

    def test_image_validation_reencodes_and_bounds_photos(self):
        from PIL import Image
        stream=io.BytesIO();Image.new('RGB',(2000,1500),'red').save(stream,'PNG')
        result=prepare_photo(io.BytesIO(stream.getvalue()))
        image=Image.open(io.BytesIO(result))
        self.assertEqual(image.format,'JPEG');self.assertLessEqual(max(image.size),1200)
        self.assertLessEqual(len(result),300000)
        with self.assertRaises(ValueError):prepare_photo(io.BytesIO(b'not an image'))
        with self.assertRaises(ValueError):prepare_photo(io.BytesIO(b'x'*(10*1024*1024+1)))

    def configure_requests(self, *, patch_failure=False, reconcile=None):
        calls=[]
        def request(method,path,body=None):
            calls.append((method,path,body))
            if path.startswith('git/ref/'):return {'object':{'sha':'head'}}
            if path=='git/commits/head':return {'tree':{'sha':'base-tree'}}
            if path=='git/blobs':return {'sha':'catalog-blob' if len(calls)>1 and base64.b64decode(body['content']).startswith(b'{') else 'image-blob'}
            if path=='git/trees':return {'sha':'new-tree'}
            if path=='git/commits':return {'sha':'new-commit'}
            if path.startswith('git/refs/'):
                if patch_failure:raise RuntimeError('network interrupted')
                return {'object':{'sha':'new-commit'}}
            raise AssertionError(path)
        self.store.request=request
        self.store.load=Mock(side_effect=[(self.catalog,'expected')]+([reconcile] if reconcile else []))
        return calls

    def test_publish_has_atomic_catalog_and_photo_tree_without_forcing(self):
        original=copy.deepcopy(self.catalog)
        path='collection/uploads/'+'b'*32+'.jpg'
        self.catalog['items'][0]['src']=path
        calls=self.configure_requests()
        sha=self.store.save(self.catalog,'expected',{path:b'\xff\xd8test'})
        self.assertEqual(sha,'catalog-blob')
        tree=next(b for m,p,b in calls if p=='git/trees')
        self.assertEqual(tree['base_tree'],'base-tree')
        self.assertEqual({x['path'] for x in tree['tree']},{'frontend/'+path,'data/collection.json'})
        ref=calls[-1];self.assertEqual(ref[0],'PATCH');self.assertIs(ref[2]['force'],False)
        commit=next(b for m,p,b in calls if m=='POST' and p=='git/commits')
        self.assertEqual(commit['parents'],['head'])

    def test_stale_catalog_rejected_before_upload(self):
        calls=self.configure_requests()
        with self.assertRaisesRegex(RuntimeError,'newer collection'):
            self.store.save(self.catalog,'stale',{})
        self.assertFalse(any(m=='POST' for m,_,_ in calls))

    def test_unknown_publish_reconciles_instead_of_repeating_write(self):
        calls=self.configure_requests(patch_failure=True,reconcile=(validate_catalog(self.catalog),'published-sha'))
        self.assertEqual(self.store.save(self.catalog,'expected',{}),'published-sha')
        self.assertEqual(sum(m=='PATCH' for m,_,_ in calls),1)

    def test_concurrent_ref_change_keeps_newer_remote_collection(self):
        newer=copy.deepcopy(self.catalog);newer['items'][0]['material']='Metal'
        calls=self.configure_requests(patch_failure=True,reconcile=(newer,'newer-sha'))
        with self.assertRaises(RuntimeError):self.store.save(self.catalog,'expected',{})
        self.assertEqual(sum(m=='PATCH' for m,_,_ in calls),1)


if __name__=='__main__':unittest.main()
