# Local model artifacts

The Marketplace API uses separate models for English and Vietnamese. Run the commands below from `backend-api/backend` after installing `requirements-nlp.txt`.

Model binaries, checkpoints and raw datasets are not synchronized in this branch. ARTIFACTS.json records hashes and sizes of the runtime artifacts without their contents. Missing artifacts produce HTTP 503 for model prediction; this is intentional, not a heuristic replacement. URL collection/storage can still run without an NLP artifact.

Optional DistilBERT: install requirements-ai.txt, provision a local checkpoint and adapter, and configure MODEL_PATH. The adapter resolves a local checkpoint folder beside this file if the training-machine absolute path is unavailable. Do not unpickle artifacts from untrusted sources.

## Marketplace models

- English OR/CG. Run `python -m ml.train_market_model --data PATH_TO_AUTHORIZED_DATA.csv --output-dir ml/models`, or place the trusted `fake_review_model.joblib` and matching metadata here.
- Vietnamese spam scoring. Download the pinned files in the `runtime_marketplace.vietnamese_spam` entry of [ARTIFACTS.json](ARTIFACTS.json) from the [ViSoBERT model repository](https://huggingface.co/visolex/visobert-spam-binary/tree/fe092af8120ce1070a4730cd05a1e4f4f3f5af75) into `ml/models/vi_spam`. Verify the recorded SHA-256 values before use. The application uses the model weights, configuration and SentencePiece vocabulary locally.
- Vietnamese text normalization. Obtain the `train.csv`, `dev.csv` and `test.csv` files from [ViLexNorm](https://github.com/ngxtnhi/ViLexNorm), attributed to Nguyen, Le and Nguyen (EACL 2024), and respect its CC BY-NC-SA 4.0 dataset license. Run `python -m ml.train_vi_normalizer --data-dir PATH_TO_VILEXNORM --output-dir ml/models`. The normalizer provides a readable form of informal Vietnamese alongside the original review.
