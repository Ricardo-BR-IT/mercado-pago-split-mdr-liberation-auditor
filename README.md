# Mercado Pago Split & MDR Liberation Auditor (MERCADOPAGO)

Automates the exact matching of Mercado Pago gross collections against variable D+0, D+14, and D+30 net liberation liquidity, detecting MDR variances and marketplace split leakage.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/mercadopago/mercado-pago-split-mdr-liberation-auditor
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/mercadopago/mercado-pago-split-mdr-liberation-auditor/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/mercadopago/mercado-pago-split-mdr-liberation-auditor`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/mercado-pago-split-mdr-liberation-auditor/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
