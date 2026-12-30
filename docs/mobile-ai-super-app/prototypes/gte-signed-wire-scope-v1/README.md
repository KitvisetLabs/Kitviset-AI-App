# Synthetic signed wire scope (2026-12-30 ICT)
Research owner: Kanutsanan Pongpanna.

[R92 typed fixture](../gte-signed-fixture-type-scope-v1/README.md) exact 8cfb92bdf9f44ce876f2ddd9c5cd6078583b1831. Canonical JSON signature over parsed object must not imply exact original bytes. Test duplicate generation key/whitespace with same parsed map and canonical signature; strict canonical wire and unique-key parser deny, including raw-signed duplicate and non-map. Public fixture key, no authority/protected freshness, model/native, or financial operations; independent quant scope ungrounded. PyCA 50.0.0 [exact release and license](https://github.com/pyca/cryptography/tree/dcb7050b807b00392fa9fe2eac7cb362fcf355cc). Conditional adverse test.

Run `python docs/mobile-ai-super-app/prototypes/gte-signed-wire-scope-v1/wire.py`. Actual immutable host CI52782376754 passed: canonical typed ticket admitted; parsed duplicate-generation and trailing-whitespace aliases falsely accepted under parsed-object gate, strict canonical unique-key wire denied both, raw-signed duplicate and non-map deny. Public-key toy only, no actual authority/protected freshness. [Raw result](validation-result.json).
