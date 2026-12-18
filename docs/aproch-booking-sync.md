# Aproch booking sync

Aproch owns booking and payment status. When its test gateway confirms a session, the same database transaction records a pending NGS Booking Delivery. A background worker sends the session ID, amount in paise, and currency to NGS ERP. A scheduled job retries failed deliveries with a delay of up to 30 minutes. The receipt tracks the returned invoice and delivery attempts.

NGS ERP accepts the request through a POST endpoint configured for a dedicated API account. It selects the ERPNext company, customer and service item from site configuration and writes a draft Sales Invoice. The NGS Aproch Booking receipt uses the session ID as its database primary key. The receipt and invoice commit together. A replay with matching details returns the existing invoice. A replay with conflicting details fails validation.

## QA configuration

Migrate both sites. In the NGS QA site's `site_config.json`, set `ngs_aproch_test_booking` to an object containing `user`, `company`, `customer` and `item`. Use a dedicated API account with no Desk roles. ERPNext's invoice validation requires Account Select and Item Read permissions. Grant those through a dedicated role, with User Permissions limiting access to the configured company, its receivables and income accounts, and the configured service item. The company must use INR and the draft total must match the booking amount.

In the Aproch demo site's `site_config.json`, set `aproch_ngs_test_booking` to an object containing `url` and `token`. The URL is the NGS site origin reachable from the Aproch worker. The token is the dedicated user's Frappe API key and secret joined by a colon. Keep this configuration in site secrets. The local demo connects the worker and the QA frontend over a private Docker network. Reattach those two containers if Compose recreates them.

Complete a simulator booking through Aproch. In Aproch Desk, open NGS Booking Delivery to see the linked invoice number. In NGS ERP, look up that invoice or the NGS Aproch Booking receipt. An operator can replay the delivery from the Aproch worker.

```sh
bench --site aproch.localhost execute aproch.finance.ngs_booking.deliver \
  --args '["SES-00001"]' --kwargs '{"replay": True}'
```

The replay returns the same invoice number with `created: false`. This connector is scoped to test bookings and draft invoices. Live payment, refund and rescheduling sync require a separate workflow.
