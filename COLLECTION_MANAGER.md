# NAF Collection Manager

Open https://naf-business-card.streamlit.app/?page=collection and sign in with the existing card admin password. The portal uses the same server-side Streamlit Secrets and GitHub connection as the original card editor. No passwords or tokens belong in this repository or in a product description.

## Everyday use

1. **Add photos:** choose a category, upload one photo or a batch, enter material and available sizes, then select **Add photos to draft**. Up to 20 new or replacement photos can be published together. JPG, PNG and WebP are supported, up to 10 MB and 25 megapixels per original. The server resizes photos and removes embedded metadata.
2. **Edit items:** choose the item by name, update its category, material, sizes, extra details, stock or visibility, and select **Save item to draft**. Use **Replace photo** to swap an image. The display-position field changes its order. Removing an item affects only the draft until publishing; old image files remain in repository history.
3. **Categories:** rename categories, set their welcoming empty-state message, or add a new category. Up to 12 categories and 400 photos are supported.
4. **Preview & publish:** optionally preview the card, then select **Publish collection**. Open or refresh the business card to see the published result. Already-open visitor pages keep their current view until refreshed. Publishing photos can also cause Streamlit to redeploy briefly.

Enter sizes as comma-separated text, for example `2.4, 2.6, 2.8`. They remain size labels, never decimal measurements. `One size` and `Adjustable` also work. Batch details apply to every photo in that batch; edit individual items afterward when needed.

Existing 29 Jhumkas and 13 Chooriyan photos are migrated with their current stock settings. Materials and sizes start blank because those facts have not been confirmed per item. Blank details prompt visitors to ask on Instagram.

## What visitors see

- Visible products appear under their assigned category with an In stock or Out of stock badge.
- The info icon and photo both open the enlarged image and floating details card.
- Material, sizes and extra details appear only when entered. Text is rendered as text, not HTML.
- The home carousel draws from visible items in all categories and retains the existing timing, direction and fade.
- Empty categories show their welcome message.

## Drafts and publishing

Draft changes stay only in the signed-in server session until published. Keep that session open until you publish. Reloading the published collection discards an unpublished draft only after checking the confirmation box.

Images and catalog changes publish in one Git commit, so a collection cannot refer to a half-uploaded batch. The publisher checks the saved catalog version, builds on the latest branch, and never force-updates the branch. If another change wins a race, the draft remains available and the publish is rejected. If a response is interrupted, use **Check publish status** before retrying.

The saved catalog is `data/collection.json`. New images receive unique paths under `frontend/collection/uploads/`. This repository is public, so uploaded photos and item information are public; hiding or removing a photo removes it from the card but does not make its Git history private. Original card data and private analytics remain separate.

## One-time configuration, only if the original editor is not configured

In the existing app's Streamlit Secrets, use the `admin_password` and `[github]` settings described in `secrets.example.toml`. The password must have at least 16 characters. The fine-grained GitHub token must be limited to this repository with **Contents: read and write**. The existing public repository is `nhafsa72/naf-business-card`, branch `main`. Keep credentials in Streamlit Secrets; the frontend receives no token. The same password opens the existing `?page=admin` and `?page=analytics` screens.

## Verification

Run `python -m unittest discover -s tests -p test_collection.py -v` for migration, input validation, image processing, atomic publish payloads, stale drafts and interrupted-publish reconciliation. Frontend browser checks cover mobile/desktop layouts, info buttons, material and size details, stock updates, dynamic categories, hidden items and the home preview.
