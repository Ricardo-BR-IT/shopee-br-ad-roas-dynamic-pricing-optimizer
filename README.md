# Shopee-BR Ad-ROAS Dynamic Pricing Optimizer (SHOPEE)

Automatically adjusts product prices in real-time to maintain a target ROAS by factoring in the 20% total commission (14% base + 6% FSS) and real-time Shopee Ads CPC data. It prevents 'zombie sales' where ad-spend exceeds the net margin after fixed item fees.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/shopee/shopee-br-ad-roas-dynamic-pricing-optimizer
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/shopee/shopee-br-ad-roas-dynamic-pricing-optimizer/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/shopee/shopee-br-ad-roas-dynamic-pricing-optimizer`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/shopee-br-ad-roas-dynamic-pricing-optimizer/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
