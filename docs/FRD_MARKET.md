# FRD Market

The integrated application uses React, FastAPI, PostgreSQL and Flutter. Customers can find a product and verify its approved reviews. Shop owners manage their own catalog. Staff can review flagged products and shops and inspect reviewer IDs according to their role.

## Start on a new machine

1. Follow the Python setup in [the README](../README.md), configure a local PostgreSQL database in `backend-api/backend/.env` and set your own private session secret. Initialize the application's tables using its database setup. For NLP, install `backend-api/backend/requirements-nlp.txt` and follow [model setup](../backend-api/backend/ml/models/README.md).
2. Generate the synthetic data with `node scripts/export_marketplace_catalog.mjs catalog.json` from the project root. To populate a new development database, run `python scripts/seed_marketplace.py catalog.json`. The seed adds missing Marketplace rows. Existing rows and review history are preserved by the seed.
3. In `frontend-web`, run `npm ci` and `npm run build`.
4. For the Flutter web client, run `flutter pub get` and `flutter build web --base-href /mobile/` in `frontend_mobile`.
5. From the project root, run `python scripts/run_marketplace.py 5208`. Open the printed URL. The storefront is at `/marketplace`, product verification at `/review-check`, management at `/marketplace/admin/shops` and the optional Flutter web app at `/mobile/`.

## Demo scope

The synthetic catalog includes 25 shops, 625 products and 391,952 reviews. Five shops have 7 of 25 products that warrant a closer look (28%). The other shops are below the 20% shop warning threshold. The warning flag comes from the shop assessment API. Review analysis uses the stored text and model output where a compatible model is available. The shop overview aggregates review rules and ratings across published products.

NLP scores and synthetic warning scenarios support review screening. Product origin or authenticity requires supporting evidence such as traceable documentation.
